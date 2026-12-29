"""Silent Duress Mode (Anti-'Digital Arrest' Shield) router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_client_ip, get_current_user
from app.database import get_db
from app.models.handshake import DuressEvent
from app.models.user import User
from app.schemas.platform import DuressEventOut, DuressTriggerRequest
from app.services.duress_service import trigger_duress_mode

router = APIRouter(prefix="/duress", tags=["Silent Duress Shield"])


@router.post(
    "/trigger",
    response_model=DuressEventOut,
    summary="Silently alert Trusted Family Guardian & Bank War Room during coercion",
)
async def trigger_duress(
    payload: DuressTriggerRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await trigger_duress_mode(
        db=db,
        user=user,
        client_platform=payload.client_platform,
        note=payload.note,
        ip_address=get_client_ip(request),
    )
    return DuressEventOut.model_validate(event)


@router.get(
    "/events",
    response_model=list[DuressEventOut],
    summary="List silent duress events (own events for citizen; all for bank SOC)",
)
async def list_duress_events(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(DuressEvent).order_by(DuressEvent.created_at.desc()).limit(30)
    if user.role == "citizen":
        stmt = stmt.where(DuressEvent.user_id == user.id)
    rows = (await db.execute(stmt)).scalars().all()
    return [DuressEventOut.model_validate(r) for r in rows]
