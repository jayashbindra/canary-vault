"""Mutual bank handshake session and silent duress event models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.user import new_id, utcnow


class HandshakeSession(Base):
    __tablename__ = "handshake_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    bank_name: Mapped[str] = mapped_column(String(120), default="HDFC Bank", nullable=False)
    agent_id: Mapped[str] = mapped_column(String(64), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    secret_seed_enc: Mapped[str] = mapped_column(Text, nullable=False)
    current_code: Mapped[str] = mapped_column(String(6), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default="active", index=True, nullable=False
    )  # active | verified | expired | cancelled
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class DuressEvent(Base):
    __tablename__ = "duress_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    bank_alert_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("tripwire_alerts.id", ondelete="SET NULL"), nullable=True
    )
    guardian_notified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    guardian_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    client_platform: Mapped[str] = mapped_column(String(24), default="mobile", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
