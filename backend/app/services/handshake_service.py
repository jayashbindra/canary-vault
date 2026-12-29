"""30-second rotating HMAC-SHA256 Mutual Bank Handshake service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import store
from app.core.crypto import (
    HANDSHAKE_WINDOW_SECONDS,
    compute_handshake_code,
    decrypt_secret,
    encrypt_secret,
    generate_handshake_seed,
)
from app.core.ws_manager import ws_manager
from app.models.canary import BankApiLog
from app.models.engagement import UserTimelineEvent
from app.models.handshake import HandshakeSession
from app.models.user import User
from app.schemas.platform import HandshakeOut


def _serialize_handshake(
    session: HandshakeSession,
    customer: User | None = None,
    refresh_code: bool = True,
) -> HandshakeOut:
    now = datetime.now(timezone.utc)
    expires = session.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    remaining_session = max(0, int((expires - now).total_seconds()))
    code = session.current_code
    if refresh_code and session.status == "active" and remaining_session > 0:
        seed = decrypt_secret(session.secret_seed_enc)
        code, window_rem = compute_handshake_code(seed)
        seconds_remaining = min(remaining_session, window_rem) if remaining_session else 0
        # Show smooth session TTL countdown up to 30s for clear UX
        seconds_remaining = max(1, remaining_session)
    else:
        seconds_remaining = remaining_session

    return HandshakeOut(
        id=session.id,
        user_id=session.user_id,
        customer_name=customer.full_name if customer else None,
        bank_customer_id=customer.bank_customer_id if customer else None,
        bank_name=session.bank_name,
        agent_id=session.agent_id,
        agent_name=session.agent_name,
        department=session.department,
        reason=session.reason,
        current_code=code,
        seconds_remaining=seconds_remaining,
        status="expired" if (session.status == "active" and remaining_session <= 0) else session.status,  # type: ignore[arg-type]
        expires_at=expires,
        created_at=session.created_at,
    )


async def trigger_handshake(
    db: AsyncSession,
    customer: User,
    agent_id: str,
    agent_name: str,
    bank_name: str,
    department: str,
    reason: str,
) -> tuple[HandshakeOut, dict[str, int]]:
    now = datetime.now(timezone.utc)
    # Mark any previous active sessions for this user as expired so only the latest code stands.
    prev_rows = (
        await db.execute(
            select(HandshakeSession).where(
                HandshakeSession.user_id == customer.id, HandshakeSession.status == "active"
            )
        )
    ).scalars().all()
    for prev in prev_rows:
        prev.status = "expired"

    seed = generate_handshake_seed()
    code, _ = compute_handshake_code(seed, now.timestamp())
    expires_at = now + timedelta(seconds=HANDSHAKE_WINDOW_SECONDS)

    session = HandshakeSession(
        user_id=customer.id,
        bank_name=bank_name,
        agent_id=agent_id,
        agent_name=agent_name,
        department=department,
        reason=reason,
        secret_seed_enc=encrypt_secret(seed),
        current_code=code,
        status="active",
        expires_at=expires_at,
    )
    api_log = BankApiLog(
        method="POST",
        endpoint="/api/v1/bank/handshakes",
        api_key_masked="cv_agt...4412",
        status_code=201,
        event_type="HANDSHAKE_ISSUED",
        latency_ms=12,
        payload_summary=f"Issued 30s Mutual Handshake for {customer.bank_customer_id} ({reason}).",
    )
    db.add(session)
    db.add(api_log)
    await db.commit()
    await db.refresh(session)

    # Cache ephemeral 6-digit pairing code with 30s TTL in Redis/memory store.
    await store.set_json(
        f"handshake:user:{customer.id}",
        {"session_id": session.id, "code": code, "expires_at": expires_at.isoformat()},
        HANDSHAKE_WINDOW_SECONDS,
    )

    out = _serialize_handshake(session, customer, refresh_code=False)
    payload = out.model_dump(mode="json")
    user_sent = await ws_manager.send_user(customer.id, "HANDSHAKE_CODE", payload)
    bank_sent = await ws_manager.broadcast_bank("HANDSHAKE_TRIGGERED", payload)
    return out, {"user_clients": user_sent, "bank_war_room": bank_sent}


async def get_active_handshake(db: AsyncSession, customer: User) -> HandshakeOut | None:
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(HandshakeSession)
        .where(HandshakeSession.user_id == customer.id, HandshakeSession.status == "active")
        .order_by(HandshakeSession.created_at.desc())
        .limit(1)
    )
    session = result.scalar_one_or_none()
    if session is None:
        return None
    expires = session.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= now:
        session.status = "expired"
        await db.commit()
        return None
    return _serialize_handshake(session, customer, refresh_code=False)


async def confirm_handshake(
    db: AsyncSession, customer: User, session: HandshakeSession
) -> HandshakeOut:
    session.status = "verified"
    db.add(
        UserTimelineEvent(
            user_id=customer.id,
            event_type="handshake_verified",
            title=f"Verified bank call from {session.bank_name}",
            description=f"Matched 6-digit code with {session.agent_name} ({session.agent_id}) — {session.reason}.",
            severity="safe",
            metadata_json={"agent_id": session.agent_id, "department": session.department},
        )
    )
    await db.commit()
    await db.refresh(session)
    await store.delete(f"handshake:user:{customer.id}")
    out = _serialize_handshake(session, customer, refresh_code=False)
    payload = out.model_dump(mode="json")
    await ws_manager.send_user(customer.id, "HANDSHAKE_VERIFIED", payload)
    await ws_manager.broadcast_bank("HANDSHAKE_VERIFIED", payload)
    return out
