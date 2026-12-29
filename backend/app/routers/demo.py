"""Hackathon Live Demo Control Panel router (3 one-click simulations + reset)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.schemas.platform import DemoSimulationResponse
from app.services.demo_service import (
    reset_demo_state,
    simulate_alias_leak,
    simulate_bank_call,
    simulate_insider_breach,
)

router = APIRouter(prefix="/demo", tags=["Hackathon Demo Simulator"])


def _ensure_demo_enabled() -> None:
    if not get_settings().enable_demo_mode:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo simulator is disabled in production mode.",
        )


@router.post(
    "/simulate/insider-breach",
    response_model=DemoSimulationResponse,
    summary="[Demo 1] Simulate ₹1 canary transfer insider breach -> Bank War Room WS alert",
)
async def demo_insider_breach(db: AsyncSession = Depends(get_db)):
    _ensure_demo_enabled()
    return await simulate_insider_breach(db)


@router.post(
    "/simulate/alias-leak",
    response_model=DemoSimulationResponse,
    summary="[Demo 2] Simulate leaked bank alias scam call -> User Vault & Mobile WS alert",
)
async def demo_alias_leak(db: AsyncSession = Depends(get_db)):
    _ensure_demo_enabled()
    return await simulate_alias_leak(db)


@router.post(
    "/simulate/bank-call",
    response_model=DemoSimulationResponse,
    summary="[Demo 3] Simulate verified bank agent call -> 30s Mutual Handshake synced everywhere",
)
async def demo_bank_call(db: AsyncSession = Depends(get_db)):
    _ensure_demo_enabled()
    return await simulate_bank_call(db)


@router.post("/reset", summary="Reset live demo alerts, leaks, and active handshakes to clean state")
async def demo_reset(db: AsyncSession = Depends(get_db)):
    _ensure_demo_enabled()
    return await reset_demo_state(db)
