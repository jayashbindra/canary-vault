"""Bank Alias Identity Manager and leak event models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import new_id, utcnow


class BankAlias(Base):
    __tablename__ = "bank_aliases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    alias_email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    bank_or_vendor: Mapped[str] = mapped_column(String(120), nullable=False)
    purpose: Mapped[str] = mapped_column(String(160), default="General Banking", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="active", index=True, nullable=False
    )  # active | leaked | killed
    forwarded_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    leak_source: Mapped[str | None] = mapped_column(String(160), nullable=True)
    leaked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    killed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="aliases")  # type: ignore[name-defined]
    events: Mapped[list["AliasEvent"]] = relationship(
        back_populates="alias", cascade="all, delete-orphan"
    )


class AliasEvent(Base):
    __tablename__ = "alias_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    alias_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bank_aliases.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sender_hint: Mapped[str] = mapped_column(String(160), nullable=False)
    channel: Mapped[str] = mapped_column(String(32), default="email", nullable=False)
    is_suspicious: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    detected_source: Mapped[str | None] = mapped_column(String(160), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    alias: Mapped["BankAlias"] = relationship(back_populates="events")
