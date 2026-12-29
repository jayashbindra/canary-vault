"""Canary Decoy honeytokens, Tripwire alerts, and Bank API/Webhook log models."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, PortableJSON
from app.models.user import new_id, utcnow


class CanaryDecoy(Base):
    __tablename__ = "canary_decoys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    bank_name: Mapped[str] = mapped_column(String(120), default="HDFC Bank", nullable=False)
    decoy_name: Mapped[str] = mapped_column(String(120), nullable=False)
    watermarked_email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    watermarked_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    dummy_account_id_enc: Mapped[str] = mapped_column(Text, nullable=False)
    dummy_account_masked: Mapped[str] = mapped_column(String(64), nullable=False)
    target_system: Mapped[str] = mapped_column(String(120), nullable=False)
    table_name: Mapped[str] = mapped_column(String(120), nullable=False)
    api_key_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="armed", index=True, nullable=False
    )  # armed | triggered | contained
    last_triggered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    alerts: Mapped[list["TripwireAlert"]] = relationship(back_populates="decoy")


class TripwireAlert(Base):
    __tablename__ = "tripwire_alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    decoy_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("canary_decoys.id", ondelete="SET NULL"), index=True, nullable=True
    )
    trigger_type: Mapped[str] = mapped_column(
        String(48), nullable=False
    )  # query | export | test_transfer_1inr | duress_escalation
    staff_id: Mapped[str] = mapped_column(String(64), nullable=False)
    api_key_masked: Mapped[str] = mapped_column(String(64), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False)
    table_name: Mapped[str] = mapped_column(String(120), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="critical", nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(PortableJSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="active", index=True, nullable=False
    )  # active | contained
    contained_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    decoy: Mapped["CanaryDecoy | None"] = relationship(back_populates="alerts")


class BankApiLog(Base):
    __tablename__ = "bank_api_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    method: Mapped[str] = mapped_column(String(12), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key_masked: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=18, nullable=False)
    payload_summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
