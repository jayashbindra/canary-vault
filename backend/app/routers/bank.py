"""Bank Security Portal router: Canary Decoys, Tripwire War Room, Handshakes, Mule Intel, Logs."""

from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_roles
from app.database import get_db
from app.models.canary import BankApiLog, CanaryDecoy, TripwireAlert
from app.models.handshake import HandshakeSession
from app.models.scam import MuleIntelligence
from app.models.user import User
from app.schemas.platform import (
    BankApiLogOut,
    CanaryDecoyCreateRequest,
    CanaryDecoyOut,
    HandshakeCreateRequest,
    HandshakeOut,
    MuleIntelDashboardResponse,
    MuleIntelOut,
    TripwireAlertOut,
)
from app.services.canary_service import contain_tripwire, create_canary_decoy, export_decoys_payload
from app.services.handshake_service import _serialize_handshake, trigger_handshake

router = APIRouter(prefix="/bank", tags=["Bank Security Portal"])

bank_staff = require_roles("bank_agent", "bank_admin")
bank_admin = require_roles("bank_admin")


@router.get("/decoys", response_model=list[CanaryDecoyOut], summary="List all planted Canary Decoys")
async def list_decoys(
    _user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(select(CanaryDecoy).order_by(CanaryDecoy.created_at.desc()))
    ).scalars().all()
    return [CanaryDecoyOut.model_validate(r) for r in rows]


@router.post(
    "/decoys",
    response_model=CanaryDecoyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a realistic Indian fake customer honeytoken (Canary Decoy)",
)
async def create_decoy(
    payload: CanaryDecoyCreateRequest,
    _user: User = Depends(bank_admin),
    db: AsyncSession = Depends(get_db),
):
    decoy = await create_canary_decoy(db, payload.bank_name, payload.target_system, payload.table_name)
    return CanaryDecoyOut.model_validate(decoy)


@router.get("/decoys/export", summary="Export planted Canary Decoys as CSV or JSON")
async def export_decoys(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    _user: User = Depends(bank_admin),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(select(CanaryDecoy).order_by(CanaryDecoy.created_at.desc()))
    ).scalars().all()
    content, media_type, filename = export_decoys_payload(list(rows), format)
    db.add(
        BankApiLog(
            method="GET",
            endpoint=f"/api/v1/bank/decoys/export?format={format}",
            api_key_masked="cv_soc...9001",
            status_code=200,
            event_type="CANARY_EXPORT",
            latency_ms=19,
            payload_summary=f"Exported {len(rows)} canary decoys in {format.upper()} format.",
        )
    )
    await db.commit()
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/tripwires", response_model=list[TripwireAlertOut], summary="List live & historical Tripwire Alerts")
async def list_tripwires(
    _user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    alerts = (
        await db.execute(select(TripwireAlert).order_by(TripwireAlert.created_at.desc()).limit(50))
    ).scalars().all()
    decoys = (await db.execute(select(CanaryDecoy))).scalars().all()
    decoy_map = {d.id: d.decoy_name for d in decoys}

    return [
        TripwireAlertOut(
            id=a.id,
            decoy_id=a.decoy_id,
            decoy_name=decoy_map.get(a.decoy_id) if a.decoy_id else "Citizen Duress Shield",
            trigger_type=a.trigger_type,
            staff_id=a.staff_id,
            api_key_masked=a.api_key_masked,
            ip_address=a.ip_address,
            table_name=a.table_name,
            severity=a.severity,
            payload_json=a.payload_json,
            status=a.status,  # type: ignore[arg-type]
            contained_by=a.contained_by,
            contained_at=a.contained_at,
            created_at=a.created_at,
        )
        for a in alerts
    ]


@router.post(
    "/tripwires/{alert_id}/contain",
    response_model=TripwireAlertOut,
    summary="1-Click 'Lock Compromised Session' containment action",
)
async def contain_tripwire_endpoint(
    alert_id: str,
    user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    alert = (
        await db.execute(select(TripwireAlert).where(TripwireAlert.id == alert_id))
    ).scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tripwire alert not found.")
    decoy = None
    if alert.decoy_id:
        decoy = (
            await db.execute(select(CanaryDecoy).where(CanaryDecoy.id == alert.decoy_id))
        ).scalar_one_or_none()
    updated, _ = await contain_tripwire(
        db, alert, decoy, f"{user.full_name} ({user.employee_id or user.role})"
    )
    return TripwireAlertOut(
        id=updated.id,
        decoy_id=updated.decoy_id,
        decoy_name=decoy.decoy_name if decoy else "Citizen Duress Shield",
        trigger_type=updated.trigger_type,
        staff_id=updated.staff_id,
        api_key_masked=updated.api_key_masked,
        ip_address=updated.ip_address,
        table_name=updated.table_name,
        severity=updated.severity,
        payload_json=updated.payload_json,
        status=updated.status,  # type: ignore[arg-type]
        contained_by=updated.contained_by,
        contained_at=updated.contained_at,
        created_at=updated.created_at,
    )


@router.post(
    "/handshakes",
    response_model=HandshakeOut,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger a live 30-second rotating Mutual Bank Handshake for a customer",
)
async def create_handshake(
    payload: HandshakeCreateRequest,
    user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    customer = (
        await db.execute(
            select(User).where(User.bank_customer_id == payload.customer_id.strip())
        )
    ).scalar_one_or_none()
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer ID '{payload.customer_id}' not found. Demo ID: CV-HDFC-10482.",
        )

    out, _ = await trigger_handshake(
        db=db,
        customer=customer,
        agent_id=user.employee_id or "AG-4412",
        agent_name=user.full_name,
        bank_name=user.bank_name,
        department=payload.department or user.department or "Fraud Verification Desk",
        reason=payload.reason.strip(),
    )
    return out


@router.get(
    "/handshakes",
    response_model=list[HandshakeOut],
    summary="List recent Mutual Bank Handshake sessions",
)
async def list_handshakes(
    _user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(HandshakeSession).order_by(HandshakeSession.created_at.desc()).limit(20)
        )
    ).scalars().all()
    users = (await db.execute(select(User))).scalars().all()
    umap = {u.id: u for u in users}
    return [_serialize_handshake(s, umap.get(s.user_id), refresh_code=False) for s in rows]


@router.get(
    "/mule-intel",
    response_model=MuleIntelDashboardResponse,
    summary="Cross-Bank Mule Intelligence Feed with chart aggregations",
)
async def mule_intel(
    _user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(MuleIntelligence).order_by(MuleIntelligence.risk_score.desc())
        )
    ).scalars().all()

    by_bank = Counter()
    by_cat = Counter()
    for r in rows:
        by_bank[r.primary_bank] += r.report_count
        by_cat[r.category.replace("_", " ").title()] += r.report_count

    weekly_trend = [
        {"day": "Mon", "flagged": 14, "frozen": 9, "canaryHits": 1},
        {"day": "Tue", "flagged": 19, "frozen": 12, "canaryHits": 2},
        {"day": "Wed", "flagged": 16, "frozen": 14, "canaryHits": 1},
        {"day": "Thu", "flagged": 27, "frozen": 21, "canaryHits": 3},
        {"day": "Fri", "flagged": 31, "frozen": 24, "canaryHits": 2},
        {"day": "Sat", "flagged": 24, "frozen": 20, "canaryHits": 1},
        {"day": "Sun", "flagged": 22, "frozen": 18, "canaryHits": 2},
    ]

    return MuleIntelDashboardResponse(
        entries=[MuleIntelOut.model_validate(r) for r in rows],
        hotspots_by_bank=[{"bank": k, "reports": v} for k, v in by_bank.most_common()],
        weekly_trend=weekly_trend,
        category_breakdown=[{"category": k, "reports": v} for k, v in by_cat.most_common()],
    )


@router.get(
    "/logs",
    response_model=list[BankApiLogOut],
    summary="Mock Bank API Key & Webhook delivery log panel",
)
async def api_logs(
    _user: User = Depends(bank_staff),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(select(BankApiLog).order_by(BankApiLog.created_at.desc()).limit(40))
    ).scalars().all()
    return [BankApiLogOut.model_validate(r) for r in rows]
