import asyncio
import json
import unittest
from datetime import datetime, timezone
import httpx
from clients.moonbase_client import MoonbaseClient, MoonbaseError, moonbase_platform, parse_moonbase_time

TRIAL = {"id": "trial-1", "status": "Active", "expiresAt": "2027-01-19T12:00:00.1234567Z"}

def client(handler) -> MoonbaseClient:
    return MoonbaseClient("https://shop.test/", "secret", transport=httpx.MockTransport(handler), backoff=0, total_timeout=5)

def run(coro):
    return asyncio.run(coro)

class StartTrialTest(unittest.TestCase):
    def test_sends_device_and_maps_platform(self):
        seen = []
        def handler(request: httpx.Request):
            seen.append(request)
            return httpx.Response(200, json=TRIAL)
        trial = run(client(handler).start_trial("stog beta", "Studio Mac", "sig-1", app_version="0.0.1", platform="macOS 26.1 arm64"))
        self.assertEqual(trial.id, "trial-1")
        self.assertEqual(trial.expires_at, datetime(2027, 1, 19, 12, 0, 0, 123456, tzinfo=timezone.utc))
        request = seen[0]
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.url.raw_path.split(b"?")[0], b"/api/trials/stog%20beta/request")
        self.assertEqual(request.url.params["platform"], "Mac")
        self.assertEqual(request.url.params["appVersion"], "0.0.1")
        self.assertEqual(request.headers["Api-Key"], "secret")
        self.assertEqual(json.loads(request.content), {"deviceName": "Studio Mac", "deviceSignature": "sig-1"})

    def test_retries_5xx_and_network_errors(self):
        calls = []
        def handler(request):
            calls.append(1)
            if len(calls) == 1:
                raise httpx.ConnectError("refused")
            if len(calls) == 2:
                return httpx.Response(503, text="busy")
            return httpx.Response(200, json=TRIAL)
        self.assertEqual(run(client(handler).start_trial("p", "d", "s")).id, "trial-1")
        self.assertEqual(len(calls), 3)

    def test_gives_up_after_two_retries(self):
        calls = []
        def handler(request):
            calls.append(1)
            return httpx.Response(500, text="down")
        with self.assertRaises(MoonbaseError) as ctx:
            run(client(handler).start_trial("p", "d", "s"))
        self.assertEqual(ctx.exception.status, 500)
        self.assertEqual(len(calls), 3)

    def test_never_retries_4xx(self):
        calls = []
        def handler(request):
            calls.append(1)
            return httpx.Response(400, text="trials disabled")
        with self.assertRaises(MoonbaseError) as ctx:
            run(client(handler).start_trial("p", "d", "s"))
        self.assertEqual(ctx.exception.status, 400)
        self.assertEqual(len(calls), 1)

    def test_malformed_trial(self):
        with self.assertRaises(MoonbaseError):
            run(client(lambda request: httpx.Response(200, json={"id": "x"})).start_trial("p", "d", "s"))
        with self.assertRaises(MoonbaseError):
            run(client(lambda request: httpx.Response(200, text="not json")).start_trial("p", "d", "s"))

class TokenTest(unittest.TestCase):
    def test_token_is_trimmed(self):
        def handler(request):
            self.assertEqual(request.url.path, "/api/trials/trial-1/token")
            return httpx.Response(200, text=" header.payload.sig\n")
        self.assertEqual(run(client(handler).get_trial_token("trial-1")), "header.payload.sig")

    def test_empty_token(self):
        with self.assertRaises(MoonbaseError):
            run(client(lambda request: httpx.Response(200, text="  ")).get_trial_token("trial-1"))

class HelpersTest(unittest.TestCase):
    def test_platforms(self):
        cases = {"": "", "macOS 26.1 arm64": "Mac", "Darwin": "Mac", "Windows 11": "Windows", "Linux": "Linux",
                 "universal": "Universal", "acceptance-script": "Unknown"}
        for value, want in cases.items():
            self.assertEqual(moonbase_platform(value), want, value)

    def test_times(self):
        self.assertEqual(parse_moonbase_time("2027-01-19T12:00:00Z"), datetime(2027, 1, 19, 12, tzinfo=timezone.utc))

if __name__ == "__main__":
    unittest.main()
