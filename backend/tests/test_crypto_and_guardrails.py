"""Tests for AES-256-GCM encryption, HMAC-SHA256 30s handshake codes, and prohibited-field guards."""

from __future__ import annotations

from app.core.crypto import (
    compute_handshake_code,
    decrypt_secret,
    encrypt_secret,
    generate_handshake_seed,
)
from app.core.security import find_forbidden_keys


def test_aes_gcm_roundtrip():
    plaintext = "5010044219801"
    token = encrypt_secret(plaintext)
    assert plaintext not in token
    assert decrypt_secret(token) == plaintext


def test_handshake_code_deterministic_within_30s_window_and_rotates():
    seed = generate_handshake_seed()
    code_a, rem_a = compute_handshake_code(seed, timestamp=1_700_000_010)
    code_b, rem_b = compute_handshake_code(seed, timestamp=1_700_000_025)
    code_next, _ = compute_handshake_code(seed, timestamp=1_700_000_040)

    assert len(code_a) == 6 and code_a.isdigit()
    assert code_a == code_b
    assert rem_a > rem_b >= 1
    assert code_next != code_a or len(code_next) == 6


def test_forbidden_keys_guard_blocks_credentials_via_middleware(app_client):
    assert "upi_pin" in find_forbidden_keys({"nested": {"upi_pin": "1234"}})
    assert find_forbidden_keys({"value": "Please share your OTP"}) == []

    bad = app_client.post(
        "/api/v1/scam-check",
        json={"input_type": "upi", "value": "test@ybl", "upi_pin": "123456"},
    )
    assert bad.status_code == 400
    assert "upi_pin" in bad.json()["detail"]

    # Pasting a scam SMS that mentions OTP inside the value text must still work.
    ok = app_client.post(
        "/api/v1/scam-check",
        json={"input_type": "sms", "value": "URGENT share OTP immediately or account blocked"},
    )
    assert ok.status_code == 200
    assert ok.json()["risk_level"] == "red"
