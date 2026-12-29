"""Scam checker, radar, report, and evidence pack schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ScamCheckRequest(BaseModel):
    input_type: Literal["upi", "phone", "sms", "url", "qr"]
    value: str = Field(min_length=3, max_length=2000)


class ScamCheckResponse(BaseModel):
    id: str
    input_type: str
    input_value_masked: str
    trust_score: int = Field(ge=0, le=100)
    risk_level: Literal["green", "yellow", "red"]
    verdict: str
    category: str
    reasons: list[str]
    recommendations: list[str]
    report_count_match: int = 0
    llm_enriched: bool = False
    created_at: datetime


class PublicStatsResponse(BaseModel):
    total_scans: int
    scams_blocked: int
    estimated_inr_saved: int
    active_decoys: int
    leaks_caught: int
    verified_handshakes: int


class ScamReportOut(BaseModel):
    id: str
    category: str
    title: str
    description: str
    scammer_identifier: str
    money_lost: bool
    amount_inr: float | None = None
    txn_ref: str | None = None
    channel: str
    report_count: int
    region: str
    status: str
    attachments_json: list[dict[str, Any]] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class ScamReportCreateRequest(BaseModel):
    category: str = Field(min_length=2, max_length=64)
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=10, max_length=3000)
    scammer_identifier: str = Field(min_length=3, max_length=255)
    money_lost: bool = False
    amount_inr: float | None = Field(default=None, ge=0)
    txn_ref: str | None = Field(default=None, max_length=120)
    region: str = Field(default="Maharashtra", max_length=80)
    incident_timestamp: str | None = None
    attachments: list[dict[str, Any]] = Field(default_factory=list)


class ScamReportCreateResponse(BaseModel):
    report: ScamReportOut
    recommended_channel: Literal["chakshu", "cybercrime_1930"]
    next_steps: list[str]
    portal_url: str
    evidence_pack_ready: bool
    reference_code: str


class EvidencePackResponse(BaseModel):
    reference_code: str
    generated_at: datetime
    helpline: str
    portal_url: str
    report: ScamReportOut
    checklist: list[str]
    formatted_summary_text: str


class UploadEvidenceResponse(BaseModel):
    file_id: str
    filename: str
    content_type: str
    size_bytes: int
    disclaimer: str
