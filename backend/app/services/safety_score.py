"""Dynamic Personal Safety Score (0-100) calculator and hygiene checklist."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alias import BankAlias
from app.models.engagement import ScamDrillAttempt
from app.models.scam import ScamCheck
from app.models.user import TrustedGuardian, User
from app.schemas.platform import HygieneItem


async def compute_safety_score(
    db: AsyncSession, user: User
) -> tuple[int, list[HygieneItem], dict[str, int]]:
    alias_rows = (
        await db.execute(select(BankAlias).where(BankAlias.user_id == user.id))
    ).scalars().all()
    active_aliases = sum(1 for a in alias_rows if a.status == "active")
    leaked_aliases = sum(1 for a in alias_rows if a.status == "leaked")
    killed_aliases = sum(1 for a in alias_rows if a.status == "killed")

    guardians_count = (
        await db.execute(
            select(func.count()).select_from(TrustedGuardian).where(TrustedGuardian.user_id == user.id)
        )
    ).scalar_one()

    checks_count = (
        await db.execute(
            select(func.count()).select_from(ScamCheck).where(ScamCheck.user_id == user.id)
        )
    ).scalar_one()

    correct_drills = (
        await db.execute(
            select(func.count(func.distinct(ScamDrillAttempt.question_id))).where(
                ScamDrillAttempt.user_id == user.id, ScamDrillAttempt.is_correct.is_(True)
            )
        )
    ).scalar_one()

    has_duress_pin = bool(user.duress_pin_hash)
    no_open_leaks = leaked_aliases == 0

    checklist = [
        HygieneItem(
            id="aliases",
            label="Use at least 2 isolated bank aliases",
            completed=active_aliases >= 2,
            weight=20,
            action_hint="Create unique aliases for loans, cards, and IPO apps.",
        ),
        HygieneItem(
            id="leaks_contained",
            label="Zero uncontained leaked aliases",
            completed=no_open_leaks,
            weight=25,
            action_hint="Kill any alias flagged CONFIRMED LEAK immediately.",
        ),
        HygieneItem(
            id="guardian",
            label="Trusted Family Guardian configured",
            completed=guardians_count >= 1,
            weight=20,
            action_hint="Add a family member to receive silent duress alerts.",
        ),
        HygieneItem(
            id="duress_pin",
            label="Silent Duress (Panic) PIN armed",
            completed=has_duress_pin,
            weight=15,
            action_hint="Protects against Digital Arrest video-call coercion.",
        ),
        HygieneItem(
            id="drills",
            label="Complete weekly scam drills",
            completed=correct_drills >= 1 or user.xp_points >= 100,
            weight=10,
            action_hint="Practice spotting fake KYC & QR collect traps.",
        ),
        HygieneItem(
            id="precheck",
            label="Run pre-payment scam checks regularly",
            completed=checks_count >= 1 or active_aliases >= 3,
            weight=10,
            action_hint="Scan unknown UPI IDs, links, and SMS messages before acting.",
        ),
    ]

    score = sum(item.weight for item in checklist if item.completed)
    # Apply penalty for each active unresolved leak so the gauge visibly drops on leak events.
    if leaked_aliases > 0:
        score = max(18, score - leaked_aliases * 12)
    score = max(0, min(100, score))

    if user.safety_score != score:
        user.safety_score = score
        await db.commit()

    counts = {
        "active_aliases": active_aliases,
        "leaked_aliases": leaked_aliases,
        "killed_aliases": killed_aliases,
        "total_scam_checks": checks_count,
        "guardians_count": guardians_count,
    }
    return score, checklist, counts
