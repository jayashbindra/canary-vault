"""Live India Scam Radar public feed router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.scam import ScamReport
from app.schemas.scam import ScamReportOut

router = APIRouter(prefix="/radar", tags=["Live India Scam Radar"])


@router.get("", response_model=list[ScamReportOut], summary="Fetch trending Indian scam reports")
async def list_radar(
    category: str | None = Query(default=None, description="Filter by scam category"),
    q: str | None = Query(default=None, description="Search title, description, or identifier"),
    limit: int = Query(default=30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(ScamReport)
    if category and category != "all":
        stmt = stmt.where(ScamReport.category == category)
    if q and q.strip():
        needle = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                ScamReport.title.ilike(needle),
                ScamReport.description.ilike(needle),
                ScamReport.scammer_identifier.ilike(needle),
                ScamReport.region.ilike(needle),
            )
        )
    stmt = stmt.order_by(ScamReport.report_count.desc(), ScamReport.created_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [ScamReportOut.model_validate(r) for r in rows]
