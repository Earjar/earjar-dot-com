import asyncio
import unittest
from datetime import timedelta
from clients.moonbase_client import MoonbaseError
from utils import beta_activation
from utils.beta_activation import ActivationError
from tests.fakes import NOW, FakeRepo, FakeTrials, make_codec

def run(coro):
    return asyncio.run(coro)

class ActivationTest(unittest.TestCase):
    def setUp(self):
        self.repo, self.trials, self.codec = FakeRepo(), FakeTrials(), make_codec()
        _, self.key, _ = run(beta_activation.issue_key(self.repo, self.codec, user_id=7))

    def activate(self, device="sig-1", key=None, now=NOW):
        request = {"key": key or self.key, "deviceSignature": device, "deviceName": f"Mac {device}",
                   "platform": "macOS 26.1 arm64", "appVersion": "0.0.1", "pluginFormat": "VST3"}
        return run(beta_activation.activate(self.repo, self.trials, self.codec, request, "stog-beta", now=now))

    def assertActivationError(self, code, status, **kwargs):
        with self.assertRaises(ActivationError) as ctx:
            self.activate(**kwargs)
        self.assertEqual((ctx.exception.code, ctx.exception.status), (code, status))
        return ctx.exception

    def test_first_activation_returns_token_and_starts_the_window(self):
        result = self.activate()
        self.assertEqual(result, {"token": "token-for-trial-1", "expiresAt": "2027-01-19T12:00:00Z"})
        key = self.repo.key_rows[0]
        self.assertEqual(key["status"], "active")
        self.assertEqual(key["activated_at"], NOW)
        self.assertEqual(key["expires_at"], NOW + timedelta(days=30))
        self.assertEqual(self.trials.started, [("stog-beta", "sig-1", "macOS 26.1 arm64")])

    def test_typed_key_variants_work(self):
        self.assertIn("token", self.activate(key=self.key.lower().replace("-", " ")))

    def test_same_device_gets_the_same_trial_without_asking_moonbase_again(self):
        first, again = self.activate(), self.activate()
        self.assertEqual(first, again)
        self.assertEqual(len(self.trials.started), 1)
        self.assertEqual(len(self.repo.device_rows), 1)

    def test_two_devices_then_the_limit(self):
        self.activate("sig-1")
        self.activate("sig-2")
        error = self.assertActivationError("device_limit_reached", 409, device="sig-3")
        self.assertEqual(error.message, "This key is already in use on 2 devices.")

    def test_unknown_and_malformed_keys(self):
        self.assertActivationError("invalid_key", 404, key="STOG-ZZZZ-ZZZZ-ZZZZ")
        self.assertActivationError("invalid_key", 404, key="not a key")

    def test_revoked_key(self):
        self.activate()
        run(beta_activation.revoke_key(self.repo, 7, now=NOW))
        self.assertActivationError("key_revoked", 410)
        self.assertActivationError("key_revoked", 410, device="sig-2")

    def test_window_closed_blocks_new_devices_but_not_known_ones(self):
        self.activate("sig-1")
        later = NOW + timedelta(days=31)
        self.assertActivationError("key_expired", 410, device="sig-2", now=later)
        self.assertIn("token", self.activate("sig-1", now=later))

    def test_moonbase_says_the_trial_already_expired(self):
        self.trials.status = "Expired"
        self.assertActivationError("key_expired", 410)
        self.assertEqual(self.repo.device_rows, [])

    def test_moonbase_down(self):
        self.trials.fail_with = MoonbaseError(0, "ConnectError")
        self.assertActivationError("upstream_unavailable", 502)
        self.trials.fail_with = MoonbaseError(400, "trials disabled")
        self.assertActivationError("upstream_unavailable", 502)
        self.assertEqual(self.repo.device_rows, [])

    def test_token_failure_after_saving_retries_as_a_known_device(self):
        original = self.trials.get_trial_token
        async def fail_once(trial_id):
            self.trials.get_trial_token = original
            raise MoonbaseError(503, "busy")
        self.trials.get_trial_token = fail_once
        self.assertActivationError("upstream_unavailable", 502)
        self.assertEqual(len(self.repo.device_rows), 1)
        self.assertEqual(self.activate()["token"], "token-for-trial-1")
        self.assertEqual(len(self.trials.started), 1)

    def test_concurrent_new_devices_cannot_pass_the_limit(self):
        async def burst():
            requests = [{"key": self.key, "deviceSignature": f"sig-{i}", "deviceName": "d"} for i in range(5)]
            return await asyncio.gather(*(beta_activation.activate(self.repo, self.trials, self.codec, r, "p", now=NOW) for r in requests),
                                        return_exceptions=True)
        results = run(burst())
        self.assertEqual(sum(1 for r in results if isinstance(r, dict)), 2)
        self.assertEqual(len(self.repo.device_rows), 2)

class IssueAndInfoTest(unittest.TestCase):
    def setUp(self):
        self.repo, self.codec = FakeRepo(), make_codec()

    def test_issue_is_idempotent_and_never_stores_the_key(self):
        _, key, created = run(beta_activation.issue_key(self.repo, self.codec, 7))
        _, again, created_again = run(beta_activation.issue_key(self.repo, self.codec, 7))
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(key, again)
        stored = self.repo.key_rows[0]
        self.assertNotIn(key.replace("-", "")[4:].encode(), stored["key_encrypted"])
        self.assertEqual(stored["key_last4"], key[-4:])

    def test_key_info_before_and_after_activation(self):
        self.assertIsNone(run(beta_activation.key_info(self.repo, self.codec, 7)))
        _, key, _ = run(beta_activation.issue_key(self.repo, self.codec, 7))
        info = run(beta_activation.key_info(self.repo, self.codec, 7, now=NOW))
        self.assertEqual((info["key"], info["status"], info["daysLeft"], info["devices"]), (key, "issued", None, []))

        trials = FakeTrials()
        run(beta_activation.activate(self.repo, trials, self.codec, {"key": key, "deviceSignature": "s", "deviceName": "Studio Mac",
                                                                     "pluginFormat": "AU"}, "p", now=NOW))
        info = run(beta_activation.key_info(self.repo, self.codec, 7, now=NOW + timedelta(days=17, hours=1)))
        self.assertEqual((info["status"], info["daysLeft"]), ("active", 13))
        self.assertEqual(info["devices"][0]["deviceName"], "Studio Mac")
        self.assertEqual(info["devices"][0]["pluginFormat"], "AU")
        info = run(beta_activation.key_info(self.repo, self.codec, 7, now=NOW + timedelta(days=40)))
        self.assertEqual((info["status"], info["daysLeft"]), ("expired", 0))

if __name__ == "__main__":
    unittest.main()
