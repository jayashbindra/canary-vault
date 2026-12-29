"""WebAuthn / Passkey challenge-response helper with local demo fallback."""

from __future__ import annotations

import base64
import secrets
from typing import Any

from app.cache import store
from app.config import get_settings

CHALLENGE_TTL_SECONDS = 180


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


async def create_registration_options(user_id: str, email: str, full_name: str) -> dict[str, Any]:
    settings = get_settings()
    challenge = _b64url(secrets.token_bytes(32))
    await store.set_json(
        f"webauthn:reg:{challenge}",
        {"user_id": user_id, "email": email, "kind": "register"},
        CHALLENGE_TTL_SECONDS,
    )
    return {
        "challenge": challenge,
        "rp": {"name": settings.webauthn_rp_name, "id": settings.webauthn_rp_id},
        "user": {
            "id": _b64url(user_id.encode("utf-8")),
            "name": email,
            "displayName": full_name,
        },
        "pubKeyCredParams": [
            {"type": "public-key", "alg": -7},   # ES256
            {"type": "public-key", "alg": -257}, # RS256
        ],
        "timeout": 60000,
        "authenticatorSelection": {
            "userVerification": "preferred",
            "residentKey": "preferred",
        },
        "attestation": "none",
    }


async def consume_registration_challenge(challenge: str) -> dict[str, Any] | None:
    key = f"webauthn:reg:{challenge}"
    data = await store.get_json(key)
    if data is not None:
        await store.delete(key)
    return data


async def create_login_options(email: str | None, credential_ids: list[str]) -> dict[str, Any]:
    settings = get_settings()
    challenge = _b64url(secrets.token_bytes(32))
    await store.set_json(
        f"webauthn:auth:{challenge}",
        {"email": email or "", "kind": "login"},
        CHALLENGE_TTL_SECONDS,
    )
    return {
        "challenge": challenge,
        "rpId": settings.webauthn_rp_id,
        "timeout": 60000,
        "userVerification": "preferred",
        "allowCredentials": [
            {"type": "public-key", "id": cid} for cid in credential_ids
        ],
    }


async def consume_login_challenge(challenge: str) -> dict[str, Any] | None:
    key = f"webauthn:auth:{challenge}"
    data = await store.get_json(key)
    if data is not None:
        await store.delete(key)
    return data
