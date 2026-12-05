"""Hashing, tokens, and field encryption. Keys are supplied by the caller; none live in source."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import uuid

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# OWASP interactive minimum for scrypt; 32 MiB of memory per hash.
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**15, 8, 1
_SCRYPT_MAXMEM = 64 * 1024 * 1024


def generate_data_key() -> str:
    return base64.b64encode(os.urandom(32)).decode()


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32, maxmem=_SCRYPT_MAXMEM
    )
    return "$".join(["scrypt", str(SCRYPT_N), str(SCRYPT_R), str(SCRYPT_P), _b64(salt), _b64(digest)])


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(digest_b64)
        actual = hashlib.scrypt(
            password.encode(),
            salt=base64.b64decode(salt_b64),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
            maxmem=_SCRYPT_MAXMEM,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    """Only this hash is stored; the token itself never reaches the database."""
    return hashlib.sha256(token.encode()).hexdigest()


def new_id() -> str:
    return str(uuid.uuid4())


def encrypt_field(key: bytes, plaintext: str, aad: str) -> str:
    """AES-GCM with a random nonce; `aad` binds the ciphertext to its column/row."""
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode(), aad.encode())
    return f"v1.{_b64(nonce)}.{_b64(ciphertext)}"


def decrypt_field(key: bytes, token: str, aad: str) -> str:
    version, nonce_b64, ciphertext_b64 = token.split(".")
    if version != "v1":
        raise ValueError("unsupported encrypted field version")
    plaintext = AESGCM(key).decrypt(
        base64.b64decode(nonce_b64), base64.b64decode(ciphertext_b64), aad.encode()
    )
    return plaintext.decode()


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()
