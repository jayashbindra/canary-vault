"""Authentication, 1-click Demo Login, WebAuthn Passkeys, and Vault App-Lock PIN router."""

from __future__ import annotations

import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.security import (
    create_access_token,
    get_client_ip,
    get_current_user,
    hash_secret,
    verify_secret,
)
from app.core.webauthn_service import (
    consume_login_challenge,
    consume_registration_challenge,
    create_login_options,
    create_registration_options,
)
from app.database import get_db
from app.models.user import User, WebAuthnCredential
from app.schemas.auth import (
    AuthTokenResponse,
    DemoLoginRequest,
    LoginRequest,
    PasskeyLoginOptionsRequest,
    PasskeyLoginVerifyRequest,
    PasskeyRegisterOptionsResponse,
    PasskeyRegisterVerifyRequest,
    PinVerifyRequest,
    PinVerifyResponse,
    UserOut,
)
from app.services.duress_service import trigger_duress_mode

router = APIRouter(prefix="/auth", tags=["Authentication & Passkeys"])

_DEMO_EMAILS = {
    "citizen": "aarav.sharma@demo.canaryvault.in",
    "bank_agent": "priya.nair@hdfc.demo.canaryvault.in",
    "bank_admin": "soc.admin@hdfc.demo.canaryvault.in",
}


@router.post("/login", response_model=AuthTokenResponse, summary="Email & password login")
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (
        await db.execute(select(User).where(User.email == payload.email.lower()))
    ).scalar_one_or_none()
    if user is None or not verify_secret(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")
    token = create_access_token(user.id, user.role, user.email)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post(
    "/demo-login",
    response_model=AuthTokenResponse,
    summary="1-Click Demo Login (citizen / bank_agent / bank_admin)",
)
async def demo_login(payload: DemoLoginRequest, db: AsyncSession = Depends(get_db)):
    if not get_settings().enable_demo_mode:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo login is disabled.")
    email = _DEMO_EMAILS[payload.role]
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo account missing; run seed script.",
        )
    token = create_access_token(user.id, user.role, user.email)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="Get authenticated user profile")
async def get_me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)


@router.post(
    "/verify-pin",
    response_model=PinVerifyResponse,
    summary="Verify CanaryVault app-lock PIN (Normal opens Vault; Panic opens Decoy + Silent Duress)",
)
async def verify_app_lock_pin(
    payload: PinVerifyRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if verify_secret(payload.pin, user.app_lock_pin_hash):
        return PinVerifyResponse(
            mode="vault",
            unlocked=True,
            message="CanaryVault unlocked.",
        )
    if verify_secret(payload.pin, user.duress_pin_hash):
        # Fire Silent Duress escalation in background without revealing anything on UI.
        await trigger_duress_mode(
            db=db,
            user=user,
            client_platform=payload.client_platform,
            note="Panic PIN entered on CanaryVault lock screen.",
            ip_address=get_client_ip(request),
        )
        # Response intentionally looks calm & identical to a normal unlock to fool coercers.
        return PinVerifyResponse(
            mode="decoy",
            unlocked=True,
            message="Vault unlocked.",
        )
    return PinVerifyResponse(
        mode="invalid",
        unlocked=False,
        message="Incorrect app-lock PIN. Try again.",
    )


@router.post(
    "/passkey/register/options",
    response_model=PasskeyRegisterOptionsResponse,
    summary="Create WebAuthn Passkey registration challenge",
)
async def passkey_register_options(user: User = Depends(get_current_user)):
    options = await create_registration_options(user.id, user.email, user.full_name)
    return PasskeyRegisterOptionsResponse(options=options)


@router.post(
    "/passkey/register/verify",
    summary="Store registered WebAuthn Passkey credential after challenge check",
)
async def passkey_register_verify(
    payload: PasskeyRegisterVerifyRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    challenge_data = await consume_registration_challenge(payload.challenge)
    if challenge_data is None or challenge_data.get("user_id") != user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired WebAuthn registration challenge.",
        )
    existing = (
        await db.execute(
            select(WebAuthnCredential).where(
                WebAuthnCredential.credential_id == payload.credential_id
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        db.add(
            WebAuthnCredential(
                user_id=user.id,
                credential_id=payload.credential_id,
                public_key=payload.public_key,
                device_label=payload.device_label,
            )
        )
        await db.commit()
    return {"registered": True, "credential_id": payload.credential_id, "device_label": payload.device_label}


@router.post(
    "/passkey/login/options",
    response_model=PasskeyRegisterOptionsResponse,
    summary="Create WebAuthn Passkey login challenge",
)
async def passkey_login_options(
    payload: PasskeyLoginOptionsRequest,
    db: AsyncSession = Depends(get_db),
):
    cred_ids: list[str] = []
    if payload.email:
        user = (
            await db.execute(select(User).where(User.email == payload.email.lower()))
        ).scalar_one_or_none()
        if user is not None:
            rows = (
                await db.execute(
                    select(WebAuthnCredential.credential_id).where(
                        WebAuthnCredential.user_id == user.id
                    )
                )
            ).scalars().all()
            cred_ids = list(rows)
    options = await create_login_options(payload.email, cred_ids)
    return PasskeyRegisterOptionsResponse(options=options)


@router.post(
    "/passkey/login/verify",
    response_model=AuthTokenResponse,
    summary="Verify WebAuthn Passkey login (supports simulated demo passkey when enabled)",
)
async def passkey_login_verify(
    payload: PasskeyLoginVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    challenge_data = await consume_login_challenge(payload.challenge)
    if challenge_data is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired WebAuthn login challenge.",
        )

    cred = (
        await db.execute(
            select(WebAuthnCredential).where(
                WebAuthnCredential.credential_id == payload.credential_id
            )
        )
    ).scalar_one_or_none()

    if cred is not None:
        cred.sign_count += 1
        user = (await db.execute(select(User).where(User.id == cred.user_id))).scalar_one()
        await db.commit()
    elif payload.simulated_demo and get_settings().enable_demo_mode:
        user = (
            await db.execute(select(User).where(User.email == _DEMO_EMAILS["citizen"]))
        ).scalar_one()
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Passkey credential not recognized.",
        )

    token = create_access_token(user.id, user.role, user.email)
    # Silence unused import warning for helper
    _ = (hash_secret, secrets)
    return AuthTokenResponse(access_token=token, user=UserOut.model_validate(user))
