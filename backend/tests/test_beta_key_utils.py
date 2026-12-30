""" the same cases as keys_test.go in the staging Go API, so both make and accept the same keys """
import re
import unittest
from utils.beta_key_utils import BetaKeyCodec, format_beta_key, generate_beta_key, last4, normalize_beta_key

def key32(byte: int) -> bytes:
    return bytes([byte]) * 32

class GenerateTest(unittest.TestCase):
    def test_format_alphabet_and_no_repeats(self):
        pattern = re.compile(r"^STOG-[0-9A-HJKMNP-TV-Z]{4}(-[0-9A-HJKMNP-TV-Z]{4}){2}$")
        keys = [generate_beta_key() for _ in range(1000)]
        for key in keys:
            self.assertRegex(key, pattern)
        self.assertEqual(len(set(keys)), len(keys))

    def test_generated_keys_normalize_back(self):
        key = generate_beta_key()
        self.assertEqual(format_beta_key(normalize_beta_key(key)), key)

class NormalizeTest(unittest.TestCase):
    def test_variants(self):
        for value in ["STOG-7KQ2-M9XD-4HP0", "stog 7kq2 m9xd 4hpo", "7KQ2M9XD4HPO", " 7kq2-m9xd-4hp0 "]:
            self.assertEqual(normalize_beta_key(value), "7KQ2M9XD4HP0", value)

    def test_lookalikes(self):
        self.assertEqual(normalize_beta_key("STOG-IIII-LLLL-1111"), "111111111111")

    def test_rejects(self):
        for value in ["", "STOG-7KQ2-M9XD", "STOG-7KQ2-M9XD-4HPA-EXTRA", "STOG-7KQ2-M9XD-4HP!", "STOG-UUUU-UUUU-UUUU", None, 1234]:
            self.assertIsNone(normalize_beta_key(value), value)

    def test_old_shop_key_format_is_rejected(self):
        # the shop's own keys (utils/license_utils.py) are 4 groups, STOG doesn't take them either
        self.assertIsNone(normalize_beta_key("STOG-7K2P-9QXM-4HDA-W3RT"))

class FormatTest(unittest.TestCase):
    def test_format_and_last4(self):
        self.assertEqual(format_beta_key("7KQ2M9XD4HP0"), "STOG-7KQ2-M9XD-4HP0")
        self.assertEqual(last4("7KQ2M9XD4HP0"), "4HP0")
        self.assertEqual(last4("AB"), "")

class CodecTest(unittest.TestCase):
    def test_hash_is_stable_and_peppered(self):
        a, a2, b = BetaKeyCodec(key32(1), key32(9)), BetaKeyCodec(key32(1), key32(8)), BetaKeyCodec(key32(2), key32(9))
        self.assertEqual(len(a.hash("7KQ2M9XD4HP0")), 32)
        self.assertEqual(a.hash("7KQ2M9XD4HP0"), a2.hash("7KQ2M9XD4HP0"))
        self.assertNotEqual(a.hash("7KQ2M9XD4HP0"), b.hash("7KQ2M9XD4HP0"))

    def test_encrypt_round_trip_with_a_new_nonce_each_time(self):
        codec = BetaKeyCodec(key32(1), key32(2))
        first, second = codec.encrypt("7KQ2M9XD4HP0"), codec.encrypt("7KQ2M9XD4HP0")
        self.assertNotEqual(first, second)
        self.assertEqual(codec.decrypt(first), "7KQ2M9XD4HP0")
        tampered = first[:-1] + bytes([first[-1] ^ 1])
        with self.assertRaises(Exception):
            codec.decrypt(tampered)
        with self.assertRaises(ValueError):
            codec.decrypt(b"\x01\x02")

    def test_rejects_short_secrets(self):
        with self.assertRaises(ValueError):
            BetaKeyCodec(bytes(31), key32(1))
        with self.assertRaises(ValueError):
            BetaKeyCodec(key32(1), bytes(16))

if __name__ == "__main__":
    unittest.main()
