"""User Vault router: overview, safety score, timeline, aliases, guardians, and handshakes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.database import get_db
from app.models.alias import BankAlias
from app.models.engagement import UserTimelineEvent
from app.models.handshake import HandshakeSession
from app.models.user import TrustedGuardian, User
from app.schemas.auth import GuardianCreateRequest, GuardianOut
from app.schemas.platform import (
    AliasCreateRequest,
    AliasOut,
    HandshakeOut,
    TimelineEventOut,
    VaultOverviewResponse,
)
from app.services.alias_service import generate_alias, kill_alias
from app.services.handshake_service import confirm_handshake, get_active_handshake
from app.services.safety_score import compute_safety_score

router = APIRouter(tags=["Citizen Vault & Aliases"])


@router.get(
    "/vault/overview",
    response_model=VaultOverviewResponse,
    summary="Fetch Personal Safety Score gauge, hygiene checklist, stats, and active bank handshake",
)
async def vault_overview(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    score, checklist, counts = await compute_safety_score(db, user)
    active_hs = await get_active_handshake(db, user)
    return VaultOverviewResponse(
        safety_score=score,
        active_aliases=counts["active_aliases"],
        leaked_aliases=counts["leaked_aliases"],
        killed_aliases=counts["killed_aliases"],
        total_scam_checks=counts["total_scam_checks"],
        guardians_count=counts["guardians_count"],
        xp_points=user.xp_points,
        streak_days=user.streak_days,
        hygiene_checklist=checklist,
        active_handshake=active_hs,
    )


@router.get(
    "/vault/timeline",
    response_model=list[TimelineEventOut],
    summary="Chronological breach, alias, scam block, and handshake timeline",
)
async def vault_timeline(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(UserTimelineEvent)
            .where(UserTimelineEvent.user_id == user.id)
            .order_by(UserTimelineEvent.created_at.desc())
            .limit(40)
        )
    ).scalars().all()
    return [TimelineEventOut.model_validate(r) for r in rows]


@router.get("/aliases", response_model=list[AliasOut], summary="List all bank aliases")
async def list_aliases(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(BankAlias)
            .where(BankAlias.user_id == user.id)
            .order_by(BankAlias.created_at.desc())
        )
    ).scalars().all()
    return [AliasOut.model_validate(r) for r in rows]


@router.post(
    "/aliases",
    response_model=AliasOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an isolated bank-specific email alias",
)
async def create_alias(
    payload: AliasCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    alias = await generate_alias(db, user, payload.bank_or_vendor, payload.purpose)
    return AliasOut.model_validate(alias)


@router.post(
    "/aliases/{alias_id}/kill",
    response_model=AliasOut,
    summary="1-Tap Kill Switch to permanently deactivate a leaked/unwanted alias",
)
async def kill_alias_endpoint(
    alias_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    alias = (
        await db.execute(
            select(BankAlias).where(BankAlias.id == alias_id, BankAlias.user_id == user.id)
        )
    ).scalar_one_or_none()
    if alias is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alias not found.")
    updated = await kill_alias(db, user, alias)
    return AliasOut.model_validate(updated)


@router.get("/guardians", response_model=list[GuardianOut], summary="List Trusted Family Guardians")
async def list_guardians(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(TrustedGuardian)
            .where(TrustedGuardian.user_id == user.id)
            .order_by(TrustedGuardian.created_at.desc())
        )
    ).scalars().all()
    return [GuardianOut.model_validate(r) for r in rows]


@router.post(
    "/guardians",
    response_model=GuardianOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a Trusted Family Guardian for Silent Duress Mode alerts",
)
async def create_guardian(
    payload: GuardianCreateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    guardian = TrustedGuardian(
        user_id=user.id,
        name=payload.name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.lower(),
        relationship_label=payload.relationship_label.strip(),
        is_primary=payload.is_primary,
    )
    db.add(guardian)
    await db.commit()
    await db.refresh(guardian)
    await compute_safety_score(db, user)
    return GuardianOut.model_validate(guardian)


@router.delete("/guardians/{guardian_id}", summary="Remove a Trusted Family Guardian")
async def delete_guardian(
    guardian_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    guardian = (
        await db.execute(
            select(TrustedGuardian).where(
                TrustedGuardian.id == guardian_id, TrustedGuardian.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if guardian is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guardian not found.")
    await db.delete(guardian)
    await db.commit()
    await compute_safety_score(db, user)
    return {"deleted": True, "id": guardian_id}


@router.get(
    "/handshakes/active",
    response_model=HandshakeOut | None,
    summary="Get active 30-second Mutual Bank Handshake (polling fallback alongside WebSocket)",
)
async def active_handshake(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_active_handshake(db, user)


@router.post(
    "/handshakes/{session_id}/confirm",
    response_model=HandshakeOut,
    summary="Confirm that the live 6-digit handshake code matches the caller",
)
async def confirm_handshake_endpoint(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = (
        await db.execute(
            select(HandshakeSession).where(
                HandshakeSession.id == session_id, HandshakeSession.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Handshake not found.")
    return await confirm_handshake(db, user, session)
