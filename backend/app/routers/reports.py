"""Smart Evidence & Complaint Builder router (Chakshu + 1930 / cybercrime.gov.in)."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.scam import ScamReport
from app.schemas.scam import (
    EvidencePackResponse,
    ScamReportCreateRequest,
    ScamReportCreateResponse,
    ScamReportOut,
    UploadEvidenceResponse,
)
from app.services.report_service import build_evidence_pack, build_guidance, build_reference_code

router = APIRouter(prefix="/reports", tags=["Evidence & Complaint Builder"])

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}


@router.post(
    "",
    response_model=ScamReportCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit scam report and route to Chakshu (no loss) or 1930 Evidence Pack (money lost)",
)
async def create_report(payload: ScamReportCreateRequest, db: AsyncSession = Depends(get_db)):
    channel = "cybercrime_1930" if payload.money_lost else "chakshu"
    report = ScamReport(
        category=payload.category.lower(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        scammer_identifier=payload.scammer_identifier.strip(),
        money_lost=payload.money_lost,
        amount_inr=payload.amount_inr if payload.money_lost else 0.0,
        txn_ref=payload.txn_ref.strip() if payload.txn_ref else None,
        channel=channel,
        evidence_metadata={"incident_timestamp": payload.incident_timestamp} if payload.incident_timestamp else {},
        attachments_json=payload.attachments,
        report_count=1,
        region=payload.region.strip(),
        status="under_review",
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    rec_channel, portal_url, steps = build_guidance(report)
    return ScamReportCreateResponse(
        report=ScamReportOut.model_validate(report),
        recommended_channel=rec_channel,  # type: ignore[arg-type]
        next_steps=steps,
        portal_url=portal_url,
        evidence_pack_ready=True,
        reference_code=build_reference_code(report),
    )


@router.post(
    "/upload-evidence",
    response_model=UploadEvidenceResponse,
    summary="Upload scam screenshot evidence (PNG/JPG/WEBP <= 5 MB; NO Aadhaar/PAN files)",
)
async def upload_evidence(file: UploadFile = File(...)):
    settings = get_settings()
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PNG, JPEG, or WEBP screenshot images are accepted (never PDFs or Aadhaar/PAN docs).",
        )
    filename_lower = (file.filename or "").lower()
    if any(word in filename_lower for word in ("aadhaar", "aadhar", "pan_card", "pancard")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Security rule: CanaryVault strictly refuses raw Aadhaar or PAN documents.",
        )

    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Screenshot exceeds 5 MB limit.",
        )

    ext = Path(file.filename or "evidence.png").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".png"
    file_id = str(uuid.uuid4())
    safe_name = f"{file_id}{ext}"
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    target = settings.upload_dir / safe_name
    target.write_bytes(data)

    return UploadEvidenceResponse(
        file_id=file_id,
        filename=safe_name,
        content_type=file.content_type or "image/png",
        size_bytes=len(data),
        disclaimer="Evidence stored for complaint dossier compilation only. Do not upload Aadhaar/PAN files.",
    )


@router.get(
    "/{report_id}/evidence-pack",
    response_model=EvidencePackResponse,
    summary="Fetch structured 1930 / cybercrime.gov.in printable Evidence Pack",
)
async def get_evidence_pack(report_id: str, db: AsyncSession = Depends(get_db)):
    report = (
        await db.execute(select(ScamReport).where(ScamReport.id == report_id))
    ).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    return build_evidence_pack(report)
