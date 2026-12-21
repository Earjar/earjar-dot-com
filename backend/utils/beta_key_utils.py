import base64
import hashlib
import hmac
import os
import secrets
from functools import lru_cache
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv

load_dotenv()

# STOG only accepts keys in this format (normaliseKey in octave-synthesizer's BetaActivator.cpp),
# keep it in step with the plugin and with keys.go in the staging Go API
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
BODY_LENGTH = 12
PREFIX = "STOG"
# people type O for 0 and I or L for 1, none of the three are in the alphabet
_LOOKALIKES = str.maketrans({"O": "0", "I": "1", "L": "1"})
_NONCE_SIZE = 12
_TAG_SIZE = 16

def generate_beta_key() -> str:
    """ e.g. STOG-7KQ2-M9XD-4HP0, 60 random bits """
    value = secrets.randbits(64)
    return format_beta_key("".join(ALPHABET[(value >> (5 * i)) & 31] for i in range(BODY_LENGTH)))

def normalize_beta_key(value) -> str | None:
    """ the 12 character key body from what someone typed or pasted, None when it isn't a key """
    if not isinstance(value, str):
        return None
    body = value.strip().upper().replace(" ", "").replace("-", "")
    if len(body) == BODY_LENGTH + len(PREFIX) and body.startswith(PREFIX):
        body = body[len(PREFIX):]
    # a leftover STOG means a cut off key, real keys never contain the letter O
    if body.startswith(PREFIX):
        return None
    body = body.translate(_LOOKALIKES)
    if len(body) != BODY_LENGTH or any(char not in ALPHABET for char in body):
        return None
    return body

def format_beta_key(body: str) -> str:
    if len(body) != BODY_LENGTH:
        return body
    return f"{PREFIX}-{body[0:4]}-{body[4:8]}-{body[8:12]}"

def last4(body: str) -> str:
    """ the only part of a key that's safe to log """
    return body[-4:] if len(body) >= 4 else ""

class BetaKeyCodec:
    """ keys are never stored as they are: hash() finds a key, encrypt() keeps it for the dashboard """

    def __init__(self, pepper: bytes, encryption_key: bytes):
        if len(pepper) != 32:
            raise ValueError("BETA_KEY_PEPPER must be 32 bytes")
        if len(encryption_key) != 32:
            raise ValueError("BETA_KEY_ENC_KEY must be 32 bytes")
        self._pepper = bytes(pepper)
        self._aead = AESGCM(encryption_key)

    def hash(self, body: str) -> bytes:
        """ HMAC-SHA256 with the pepper """
        return hmac.new(self._pepper, body.encode(), hashlib.sha256).digest()

    def encrypt(self, body: str) -> bytes:
        """ AES-256-GCM, nonce + ciphertext + tag, the same layout as the Go API """
        nonce = os.urandom(_NONCE_SIZE)
        return nonce + self._aead.encrypt(nonce, body.encode(), None)

    def decrypt(self, data: bytes) -> str:
        data = bytes(data)
        if len(data) < _NONCE_SIZE + _TAG_SIZE:
            raise ValueError("Encrypted beta key is too short")
        return self._aead.decrypt(data[:_NONCE_SIZE], data[_NONCE_SIZE:], None).decode()

@lru_cache(maxsize=1)
def get_codec() -> BetaKeyCodec:
    """ built from BETA_KEY_PEPPER and BETA_KEY_ENC_KEY, 32 random bytes each in base64 """
    return BetaKeyCodec(
        base64.b64decode(os.getenv("BETA_KEY_PEPPER", "")),
        base64.b64decode(os.getenv("BETA_KEY_ENC_KEY", ""))
    )
