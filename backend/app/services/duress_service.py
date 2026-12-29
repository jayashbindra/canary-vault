"""Silent Duress Mode (Anti-'Digital Arrest' Shield) escalation service."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.engagement import UserTimelineEvent
from app.models.handshake import DuressEvent
from app.models.user import TrustedGuardian, User
from app.services.canary_service import fire_tripwire


async def trigger_duress_mode(
    db: AsyncSession,
    user: User,
    client_platform: str = "mobile",
    note: str = "Silent Panic PIN entered on lock screen.",
    ip_address: str = "127.0.0.1",
) -> DuressEvent:
    guardians = (
        await db.execute(select(TrustedGuardian).where(TrustedGuardian.user_id == user.id))
    ).scalars().all()

    guardian_notified = len(guardians) > 0
    if guardians:
        names = ", ".join(g.name for g in guardians)
        guardian_summary = f"Silent SMS & email alert dispatched to {names}."
    else:
        guardian_summary = "No trusted guardian configured; escalated directly to Bank War Room."

    alert, _ = await fire_tripwire(
        db=db,
        decoy=None,
        trigger_type="duress_escalation",
        staff_id=f"CITIZEN:{user.bank_customer_id}",
        raw_api_key="cv_duress_shield_internal",
        ip_address=ip_address,
        table_name="citizen_duress_shield",
        severity="critical",
        payload={
            "citizen_name": user.full_name,
            "customer_id": user.bank_customer_id,
            "platform": client_platform,
            "guardian_notified": guardian_notified,
            "note": note,
        },
    )

    duress_event = DuressEvent(
        user_id=user.id,
        bank_alert_id=alert.id,
        guardian_notified=guardian_notified,
        guardian_summary=guardian_summary,
        client_platform=client_platform,
        status="active",
    )
    db.add(duress_event)
    db.add(
        UserTimelineEvent(
            user_id=user.id,
            event_type="duress_triggered",
            title="Silent Duress Mode activated",
            description=f"Decoy balance displayed to protect user. {guardian_summary}",
            severity="critical",
            metadata_json={"platform": client_platform, "bank_alert_id": alert.id},
        )
    )
    await db.commit()
    await db.refresh(duress_event)
    return duress_event
