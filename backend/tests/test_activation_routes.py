""" the reply shape STOG reads: flat { token, expiresAt } or { error, message }, never the { success, data } wrapper """
import asyncio
import unittest
from unittest import mock
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from routes import activation_routes
from utils import beta_activation
from tests.fakes import FakeRepo, FakeTrials, make_codec

class FakeRedis:
    def __init__(self):
        self.counts = {}

    async def incr(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    async def expire(self, key, seconds):
        return True

    async def ttl(self, key):
        return 42

class ActivationRouteTest(unittest.TestCase):
    def setUp(self):
        self.repo, self.trials, self.codec, self.redis = FakeRepo(), FakeTrials(), make_codec(), FakeRedis()
        _, self.key, _ = asyncio.run(beta_activation.issue_key(self.repo, self.codec, 7))
        app = FastAPI()

        @app.middleware("http")
        async def request_id(request: Request, call_next):
            request.state.request_id = "test"
            return await call_next(request)

        app.state.db_pool = None
        app.include_router(activation_routes.activation_route, prefix="/v1")
        patches = [
            mock.patch.object(activation_routes, "redis_client", self.redis),
            mock.patch.object(activation_routes, "moonbase_client", self.trials),
            mock.patch.object(activation_routes.beta_key_utils, "get_codec", lambda: self.codec),
            mock.patch.object(activation_routes.beta_activation, "BetaKeyRepo", lambda pool: self.repo),
            mock.patch.object(activation_routes.system_log, "insert", mock.AsyncMock()),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.client = TestClient(app)

    def post(self, body, ip="203.0.113.5"):
        return self.client.post("/v1/activate", json=body, headers={"x-forwarded-for": ip})

    def body(self, **overrides):
        return {"key": self.key, "deviceSignature": "sig-1", "deviceName": "Studio Mac", "platform": "macOS 26.1 arm64",
                "appVersion": "0.0.1", "pluginFormat": "VST3", **overrides}

    def test_success_is_flat(self):
        res = self.post(self.body())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(set(res.json()), {"token", "expiresAt"})

    def test_errors_are_flat(self):
        res = self.post(self.body(key="STOG-ZZZZ-ZZZZ-ZZZZ"))
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json(), {"error": "invalid_key", "message": "That key isn't valid. Check it on your dashboard."})

    def test_device_limit(self):
        self.post(self.body(deviceSignature="a"))
        self.post(self.body(deviceSignature="b"))
        res = self.post(self.body(deviceSignature="c"))
        self.assertEqual((res.status_code, res.json()["error"]), (409, "device_limit_reached"))

    def test_bad_requests(self):
        cases = [self.body(deviceSignature=""), self.body(deviceName=None), self.body(key=7), self.body(deviceSignature="x" * 513),
                 self.body(platform="x" * 129), ["not", "an", "object"]]
        for body in cases:
            res = self.post(body)
            self.assertEqual((res.status_code, res.json()["error"]), (400, "invalid_request"), body)
        res = self.client.post("/v1/activate", content=b"{not json", headers={"Content-Type": "application/json"})
        self.assertEqual(res.status_code, 400)
        res = self.client.post("/v1/activate", content=b"{" + b" " * 9000 + b"}", headers={"Content-Type": "application/json"})
        self.assertEqual(res.status_code, 400)

    def test_optional_fields_can_be_left_out(self):
        res = self.post({"key": self.key, "deviceSignature": "sig-9", "deviceName": "Laptop"})
        self.assertEqual(res.status_code, 200)

    def test_per_ip_limit(self):
        for _ in range(10):
            self.post(self.body(key="STOG-ZZZZ-ZZZZ-ZZZZ"))
        res = self.post(self.body())
        self.assertEqual((res.status_code, res.json()["error"], res.headers["Retry-After"]), (429, "rate_limited", "42"))
        self.assertEqual(self.post(self.body(), ip="198.51.100.9").status_code, 200)

    def test_per_key_limit(self):
        for i in range(20):
            self.post(self.body(), ip=f"192.0.2.{i}")
        res = self.post(self.body(), ip="192.0.2.200")
        self.assertEqual(res.status_code, 429)

    def test_moonbase_down_is_502(self):
        from clients.moonbase_client import MoonbaseError
        self.trials.fail_with = MoonbaseError(0, "ConnectError")
        res = self.post(self.body())
        self.assertEqual((res.status_code, res.json()["error"]), (502, "upstream_unavailable"))

if __name__ == "__main__":
    unittest.main()
