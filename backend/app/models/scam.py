"""Scam checks, community radar reports, and cross-bank mule intelligence models."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, PortableJSON
from app.models.user import new_id, utcnow


class ScamCheck(Base):
    __tablename__ = "scam_checks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    input_type: Mapped[str] = mapped_column(
        String(24), index=True, nullable=False
    )  # upi | phone | sms | url | qr
    input_value_masked: Mapped[str] = mapped_column(String(255), nullable=False)
    input_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    trust_score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_level: Mapped[str] = mapped_column(
        String(16), index=True, nullable=False
    )  # green | yellow | red
    category: Mapped[str] = mapped_column(String(64), default="general", nullable=False)
    reasons_json: Mapped[list[str]] = mapped_column(PortableJSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class ScamReport(Base):
    __tablename__ = "scam_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    scammer_identifier: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    money_lost: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    amount_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    txn_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    channel: Mapped[str] = mapped_column(
        String(32), default="community", nullable=False
    )  # chakshu | cybercrime_1930 | community
    evidence_metadata: Mapped[dict[str, Any]] = mapped_column(
        PortableJSON, default=dict, nullable=False
    )
    attachments_json: Mapped[list[dict[str, Any]]] = mapped_column(
        PortableJSON, default=list, nullable=False
    )
    report_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    region: Mapped[str] = mapped_column(String(80), default="Pan-India", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="trending", nullable=False
    )  # verified | trending | under_review
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class MuleIntelligence(Base):
    __tablename__ = "mule_intelligence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    upi_id: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    reporting_banks_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    primary_bank: Mapped[str] = mapped_column(String(100), nullable=False)
    region: Mapped[str] = mapped_column(String(80), nullable=False)
    report_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="flagged", nullable=False
    )  # flagged | frozen | monitoring
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
