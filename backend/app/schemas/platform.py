"""Vault, alias, handshake, duress, drill, bank portal, and demo schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AliasCreateRequest(BaseModel):
    bank_or_vendor: str = Field(min_length=2, max_length=120, examples=["HDFC Bank"])
    purpose: str = Field(default="Loan Application", max_length=160)


class AliasOut(BaseModel):
    id: str
    alias_email: str
    bank_or_vendor: str
    purpose: str
    status: Literal["active", "leaked", "killed"]
    forwarded_count: int
    leak_source: str | None = None
    leaked_at: datetime | None = None
    killed_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TimelineEventOut(BaseModel):
    id: str
    event_type: str
    title: str
    description: str
    severity: str
    metadata_json: dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class HygieneItem(BaseModel):
    id: str
    label: str
    completed: bool
    weight: int
    action_hint: str


class HandshakeOut(BaseModel):
    id: str
    user_id: str
    customer_name: str | None = None
    bank_customer_id: str | None = None
    bank_name: str
    agent_id: str
    agent_name: str
    department: str
    reason: str
    current_code: str
    seconds_remaining: int
    status: Literal["active", "verified", "expired", "cancelled"]
    expires_at: datetime
    created_at: datetime


class VaultOverviewResponse(BaseModel):
    safety_score: int
    active_aliases: int
    leaked_aliases: int
    killed_aliases: int
    total_scam_checks: int
    guardians_count: int
    xp_points: int
    streak_days: int
    hygiene_checklist: list[HygieneItem]
    active_handshake: HandshakeOut | None = None


class HandshakeCreateRequest(BaseModel):
    customer_id: str = Field(default="CV-HDFC-10482", min_length=3, max_length=64)
    reason: str = Field(default="Credit Card Verification", min_length=3, max_length=255)
    department: str | None = None


class DuressTriggerRequest(BaseModel):
    client_platform: Literal["web", "mobile"] = "mobile"
    note: str = Field(default="Silent Panic PIN entered on lock screen.", max_length=240)


class DuressEventOut(BaseModel):
    id: str
    user_id: str
    bank_alert_id: str | None = None
    guardian_notified: bool
    guardian_summary: str
    client_platform: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CanaryDecoyCreateRequest(BaseModel):
    bank_name: str = Field(default="HDFC Bank", max_length=120)
    target_system: str = Field(default="Loan Origination CRM", max_length=120)
    table_name: str = Field(default="crm_loan_leads_q4", max_length=120)


class CanaryDecoyOut(BaseModel):
    id: str
    bank_name: str
    decoy_name: str
    watermarked_email: str
    watermarked_phone: str
    dummy_account_masked: str
    target_system: str
    table_name: str
    api_key_fingerprint: str
    status: Literal["armed", "triggered", "contained"]
    last_triggered_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TripwireAlertOut(BaseModel):
    id: str
    decoy_id: str | None = None
    decoy_name: str | None = None
    trigger_type: str
    staff_id: str
    api_key_masked: str
    ip_address: str
    table_name: str
    severity: str
    payload_json: dict[str, Any] = {}
    status: Literal["active", "contained"]
    contained_by: str | None = None
    contained_at: datetime | None = None
    created_at: datetime


class MuleIntelOut(BaseModel):
    id: str
    upi_id: str
    risk_score: int
    category: str
    reporting_banks_count: int
    primary_bank: str
    region: str
    report_count: int
    status: str
    last_seen_at: datetime

    model_config = {"from_attributes": True}


class MuleIntelDashboardResponse(BaseModel):
    entries: list[MuleIntelOut]
    hotspots_by_bank: list[dict[str, Any]]
    weekly_trend: list[dict[str, Any]]
    category_breakdown: list[dict[str, Any]]


class BankApiLogOut(BaseModel):
    id: str
    method: str
    endpoint: str
    api_key_masked: str
    status_code: int
    event_type: str
    latency_ms: int
    payload_summary: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DrillQuestionOut(BaseModel):
    id: str
    category: str
    scenario_title: str
    prompt_text: str
    channel_preview: dict[str, Any]
    options: list[str]
    xp_reward: int
    difficulty: str
    already_answered_correctly: bool = False


class DrillListResponse(BaseModel):
    questions: list[DrillQuestionOut]
    xp_points: int
    streak_days: int
    completed_count: int


class DrillAnswerRequest(BaseModel):
    selected_index: int = Field(ge=0, le=5)


class DrillAnswerResponse(BaseModel):
    is_correct: bool
    correct_index: int
    explanation: str
    xp_earned: int
    total_xp: int
    streak_days: int


class DemoSimulationResponse(BaseModel):
    scenario: str
    summary: str
    event_id: str
    ws_delivered: dict[str, int]
    details: dict[str, Any]
