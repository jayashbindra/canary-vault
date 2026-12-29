"""Hackathon Live Demo Simulator: 3 one-click attack/defense triggers + state reset."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alias import AliasEvent, BankAlias
from app.models.canary import BankApiLog, CanaryDecoy, TripwireAlert
from app.models.engagement import UserTimelineEvent
from app.models.handshake import DuressEvent, HandshakeSession
from app.models.user import User
from app.schemas.platform import DemoSimulationResponse
from app.services.alias_service import flag_alias_leak
from app.services.canary_service import fire_tripwire
from app.services.handshake_service import trigger_handshake
from app.services.safety_score import compute_safety_score

DEMO_CITIZEN_EMAIL = "aarav.sharma@demo.canaryvault.in"
DEMO_AGENT_EMAIL = "priya.nair@hdfc.demo.canaryvault.in"


async def simulate_insider_breach(db: AsyncSession) -> DemoSimulationResponse:
    decoy = (
        await db.execute(
            select(CanaryDecoy).where(CanaryDecoy.status == "armed").limit(1)
        )
    ).scalar_one_or_none()
    if decoy is None:
        decoy = (await db.execute(select(CanaryDecoy).limit(1))).scalar_one_or_none()

    alert, ws_sent = await fire_tripwire(
        db=db,
        decoy=decoy,
        trigger_type="test_transfer_1inr",
        staff_id="EMP-INSIDER-7741",
        raw_api_key="cv_live_hdfc_crm_8a9f22d1",
        ip_address="103.21.244.88",
        table_name=decoy.table_name if decoy else "crm_loan_leads_q4",
        severity="critical",
        payload={
            "amount_inr": 1.0,
            "destination_upi": "test.verify9981@ybl",
            "decoy_email": decoy.watermarked_email if decoy else "unknown",
            "reason": "Silent ₹1 penny-drop probe detected against non-core canary honeytoken.",
        },
    )
    return DemoSimulationResponse(
        scenario="insider_breach",
        summary=f"Critical tripwire fired! ₹1 test transfer hit canary '{decoy.decoy_name if decoy else 'Decoy'}'.",
        event_id=alert.id,
        ws_delivered={"bank_war_room": ws_sent},
        details={
            "decoy_name": decoy.decoy_name if decoy else None,
            "staff_id": alert.staff_id,
            "ip_address": alert.ip_address,
            "table_name": alert.table_name,
            "api_key_masked": alert.api_key_masked,
        },
    )


async def simulate_alias_leak(db: AsyncSession) -> DemoSimulationResponse:
    citizen = (
        await db.execute(select(User).where(User.email == DEMO_CITIZEN_EMAIL))
    ).scalar_one()
    alias = (
        await db.execute(
            select(BankAlias)
            .where(BankAlias.user_id == citizen.id, BankAlias.status == "active")
            .limit(1)
        )
    ).scalar_one_or_none()
    if alias is None:
        alias = (
            await db.execute(select(BankAlias).where(BankAlias.user_id == citizen.id).limit(1))
        ).scalar_one()

    updated, ws_counts = await flag_alias_leak(
        db=db,
        user=citizen,
        alias=alias,
        sender_hint="+91-93104-XXXX (Unverified Loan Desk)",
        summary=f"Scammer addressed you using leaked alias {alias.alias_email}, proving a third-party leak at {alias.bank_or_vendor}.",
    )
    return DemoSimulationResponse(
        scenario="alias_leak",
        summary=f"CONFIRMED LEAK flagged on {updated.alias_email} — source traced to {updated.bank_or_vendor}.",
        event_id=updated.id,
        ws_delivered=ws_counts,
        details={
            "alias_email": updated.alias_email,
            "leak_source": updated.bank_or_vendor,
            "status": updated.status,
        },
    )


async def simulate_bank_call(db: AsyncSession) -> DemoSimulationResponse:
    citizen = (
        await db.execute(select(User).where(User.email == DEMO_CITIZEN_EMAIL))
    ).scalar_one()
    agent = (
        await db.execute(select(User).where(User.email == DEMO_AGENT_EMAIL))
    ).scalar_one_or_none()

    handshake, ws_counts = await trigger_handshake(
        db=db,
        customer=citizen,
        agent_id=agent.employee_id if agent and agent.employee_id else "AG-4412",
        agent_name=agent.full_name if agent else "Priya Nair",
        bank_name="HDFC Bank",
        department=agent.department if agent and agent.department else "Credit Card Fraud Ops",
        reason="Credit Card High-Value Verification",
    )
    return DemoSimulationResponse(
        scenario="bank_call",
        summary=f"Live 30-second Mutual Handshake issued: code {handshake.current_code} synced to Bank Console & Citizen App.",
        event_id=handshake.id,
        ws_delivered=ws_counts,
        details=handshake.model_dump(mode="json"),
    )


async def reset_demo_state(db: AsyncSession) -> dict[str, str]:
    """Reset transient demo alerts, leaks, and active handshakes cleanly."""
    citizen = (
        await db.execute(select(User).where(User.email == DEMO_CITIZEN_EMAIL))
    ).scalar_one_or_none()

    # Restore decoys to armed
    decoys = (await db.execute(select(CanaryDecoy))).scalars().all()
    for d in decoys:
        d.status = "armed"
        d.last_triggered_at = None

    # Keep only historical contained alerts seeded earlier (delete active/demo ones)
    await db.execute(delete(DuressEvent))
    await db.execute(delete(TripwireAlert).where(TripwireAlert.status == "active"))
    await db.execute(delete(HandshakeSession))

    if citizen is not None:
        aliases = (
            await db.execute(select(BankAlias).where(BankAlias.user_id == citizen.id))
        ).scalars().all()
        for a in aliases:
            a.status = "active"
            a.leak_source = None
            a.leaked_at = None
            a.killed_at = None
        await db.execute(delete(AliasEvent).where(AliasEvent.is_suspicious.is_(True)))
        await db.execute(
            delete(UserTimelineEvent).where(
                UserTimelineEvent.user_id == citizen.id,
                UserTimelineEvent.event_type.in_(
                    ["alias_leaked", "alias_killed", "duress_triggered", "handshake_verified"]
                ),
            )
        )
        await db.commit()
        await compute_safety_score(db, citizen)
    else:
        await db.commit()

    db.add(
        BankApiLog(
            method="POST",
            endpoint="/api/v1/demo/reset",
            api_key_masked="cv_demo...ctrl",
            status_code=200,
            event_type="DEMO_RESET",
            latency_ms=6,
            payload_summary="Demo state reset to clean armed baseline.",
        )
    )
    await db.commit()
    return {"status": "reset", "message": "Demo environment restored to clean armed baseline."}
