"""AES-256-GCM encryption and HMAC-SHA256 30-second rotating handshake codes."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import get_settings

HANDSHAKE_WINDOW_SECONDS = 30


def encrypt_secret(plaintext: str) -> str:
    """Encrypt sensitive fields (canary account IDs, handshake seeds) using AES-256-GCM."""
    key = get_settings().aes_key_bytes
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_secret(token: str) -> str:
    """Decrypt an AES-256-GCM token produced by encrypt_secret."""
    key = get_settings().aes_key_bytes
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    nonce, ciphertext = raw[:12], raw[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")


def generate_handshake_seed() -> str:
    """Generate a CSPRNG 256-bit seed encoded as base64."""
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")


def compute_handshake_code(
    seed_b64: str,
    timestamp: float | None = None,
    window_seconds: int = HANDSHAKE_WINDOW_SECONDS,
) -> tuple[str, int]:
    """Compute a 6-digit RFC-4226-style code via HMAC-SHA256 over a 30s time slot.

    Returns (zero_padded_6_digit_code, seconds_remaining_in_window).
    """
    now = time.time() if timestamp is None else timestamp
    counter = int(now // window_seconds)
    seconds_remaining = max(1, window_seconds - int(now % window_seconds))

    key = base64.urlsafe_b64decode(seed_b64.encode("ascii"))
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha256).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{code_int % 1_000_000:06d}", seconds_remaining


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()


def mask_account_id(raw_account_id: str) -> str:
    cleaned = raw_account_id.replace(" ", "").replace("-", "")
    if len(cleaned) <= 4:
        return "XXXX"
    return f"XXXX-XXXX-{cleaned[-4:]}"


def mask_api_key(api_key: str) -> str:
    if len(api_key) <= 10:
        return "cv_****"
    return f"{api_key[:6]}...{api_key[-4:]}"
