"""Bank Alias Identity Manager service (generation, leak detection, 1-tap kill switch)."""

from __future__ import annotations

import re
import secrets
import string
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ws_manager import ws_manager
from app.models.alias import AliasEvent, BankAlias
from app.models.engagement import UserTimelineEvent
from app.models.user import User
from app.services.safety_score import compute_safety_score


def _slugify(text: str, max_len: int = 10) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "", text.lower())
    return (cleaned[:max_len] or "bank")


async def generate_alias(
    db: AsyncSession, user: User, bank_or_vendor: str, purpose: str
) -> BankAlias:
    bank_slug = _slugify(bank_or_vendor.replace("bank", "").replace("india", ""), 8)
    purpose_slug = _slugify(purpose.split()[0] if purpose else "acct", 6)
    alphabet = string.ascii_lowercase + string.digits
    token = "".join(secrets.choice(alphabet) for _ in range(3))
    alias_email = f"{bank_slug}.{purpose_slug}.{token}@canaryvault.in"

    # Guarantee uniqueness
    existing = await db.execute(select(BankAlias).where(BankAlias.alias_email == alias_email))
    if existing.scalar_one_or_none() is not None:
        token = "".join(secrets.choice(alphabet) for _ in range(5))
        alias_email = f"{bank_slug}.{purpose_slug}.{token}@canaryvault.in"

    alias = BankAlias(
        user_id=user.id,
        alias_email=alias_email,
        bank_or_vendor=bank_or_vendor.strip(),
        purpose=purpose.strip(),
        status="active",
        forwarded_count=0,
    )
    db.add(alias)
    db.add(
        UserTimelineEvent(
            user_id=user.id,
            event_type="alias_created",
            title=f"Generated isolated alias for {bank_or_vendor}",
            description=f"{alias_email} assigned exclusively to {purpose}.",
            severity="safe",
            metadata_json={"alias_email": alias_email, "bank_or_vendor": bank_or_vendor},
        )
    )
    await db.commit()
    await db.refresh(alias)
    score, _, _ = await compute_safety_score(db, user)
    await ws_manager.send_user(user.id, "SAFETY_SCORE_UPDATED", {"safety_score": score})
    return alias


async def kill_alias(db: AsyncSession, user: User, alias: BankAlias) -> BankAlias:
    alias.status = "killed"
    alias.killed_at = datetime.now(timezone.utc)
    db.add(
        UserTimelineEvent(
            user_id=user.id,
            event_type="alias_killed",
            title=f"1-Tap Kill Switch activated for {alias.bank_or_vendor}",
            description=f"Alias {alias.alias_email} is now permanently deactivated. Scammers can no longer reach you through it.",
            severity="safe",
            metadata_json={"alias_email": alias.alias_email, "leak_source": alias.leak_source},
        )
    )
    await db.commit()
    await db.refresh(alias)
    score, _, _ = await compute_safety_score(db, user)
    await ws_manager.send_user(
        user.id,
        "ALIAS_KILLED",
        {"alias_id": alias.id, "alias_email": alias.alias_email, "safety_score": score},
    )
    await ws_manager.send_user(user.id, "SAFETY_SCORE_UPDATED", {"safety_score": score})
    return alias


async def flag_alias_leak(
    db: AsyncSession,
    user: User,
    alias: BankAlias,
    sender_hint: str,
    summary: str,
) -> tuple[BankAlias, dict[str, int]]:
    now = datetime.now(timezone.utc)
    alias.status = "leaked"
    alias.leak_source = alias.bank_or_vendor
    alias.leaked_at = now
    alias.forwarded_count += 1

    ev = AliasEvent(
        alias_id=alias.id,
        sender_hint=sender_hint,
        channel="call",
        is_suspicious=True,
        detected_source=alias.bank_or_vendor,
        summary=summary,
    )
    timeline = UserTimelineEvent(
        user_id=user.id,
        event_type="alias_leaked",
        title=f"CONFIRMED LEAK detected from {alias.bank_or_vendor}",
        description=f"{summary} (Alias: {alias.alias_email})",
        severity="critical",
        metadata_json={
            "alias_id": alias.id,
            "alias_email": alias.alias_email,
            "leak_source": alias.bank_or_vendor,
            "sender_hint": sender_hint,
        },
    )
    db.add(ev)
    db.add(timeline)
    await db.commit()
    await db.refresh(alias)
    await db.refresh(timeline)

    score, _, _ = await compute_safety_score(db, user)
    user_sent = await ws_manager.send_user(
        user.id,
        "ALIAS_LEAK_CONFIRMED",
        {
            "alias_id": alias.id,
            "alias_email": alias.alias_email,
            "bank_or_vendor": alias.bank_or_vendor,
            "leak_source": alias.leak_source,
            "sender_hint": sender_hint,
            "summary": summary,
            "safety_score": score,
            "leaked_at": now.isoformat(),
        },
    )
    await ws_manager.send_user(user.id, "SAFETY_SCORE_UPDATED", {"safety_score": score})
    bank_sent = await ws_manager.broadcast_bank(
        "ALIAS_LEAK_REPORTED",
        {
            "alias_email": alias.alias_email,
            "source_bank": alias.bank_or_vendor,
            "sender_hint": sender_hint,
            "summary": summary,
        },
    )
    return alias, {"user_clients": user_sent, "bank_war_room": bank_sent}
