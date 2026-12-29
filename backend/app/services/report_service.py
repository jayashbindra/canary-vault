"""Smart Evidence & Complaint Builder service (Chakshu vs 1930 / cybercrime.gov.in)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.models.scam import ScamReport
from app.schemas.scam import EvidencePackResponse, ScamReportOut


def build_reference_code(report: ScamReport) -> str:
    prefix = "CC1930" if report.money_lost else "CHKSHU"
    return f"CV-{prefix}-{report.id[:8].upper()}"


def build_guidance(report: ScamReport) -> tuple[str, str, list[str]]:
    if report.money_lost:
        return (
            "cybercrime_1930",
            "https://cybercrime.gov.in",
            [
                "Call the National Cybercrime Helpline 1930 immediately (Golden Hour freeze window).",
                "Keep your bank UTR / UPI Transaction Reference, timestamp, and debit SMS ready.",
                "Download/print your CanaryVault Evidence Pack and upload it at cybercrime.gov.in.",
                "Ask your bank fraud desk to place a temporary lien on the destination mule UPI ID.",
            ],
        )
    return (
        "chakshu",
        "https://sancharsaathi.gov.in/sfc/",
        [
            "No money was debited — report the fraudulent number/SMS/URL to Sanchar Saathi Chakshu.",
            "Block the sender across WhatsApp, SMS, and your phone dialer.",
            "Do NOT upload Aadhaar/PAN documents or call back helpline numbers found inside the SMS.",
            "Share the scammer identifier on CanaryVault Radar so other citizens are warned instantly.",
        ],
    )


def build_evidence_pack(report: ScamReport) -> EvidencePackResponse:
    ref = build_reference_code(report)
    now = datetime.now(timezone.utc)
    channel, portal_url, steps = build_guidance(report)
    out = ScamReportOut.model_validate(report)

    amount_line = f"₹{report.amount_inr:,.2f}" if report.amount_inr is not None else "₹0 (Attempted)"
    summary = "\n".join(
        [
            f"=== CANARYVAULT CYBERCRIME EVIDENCE DOSSIER ({ref}) ===",
            f"Generated At (UTC): {now.isoformat()}",
            f"Routing Channel: {'1930 / cybercrime.gov.in' if report.money_lost else 'Sanchar Saathi Chakshu'}",
            f"Category: {report.category.upper()}",
            f"Incident Title: {report.title}",
            f"Scammer UPI / Phone / URL: {report.scammer_identifier}",
            f"Financial Loss: {'YES' if report.money_lost else 'NO'} ({amount_line})",
            f"Transaction / UTR Ref: {report.txn_ref or 'N/A'}",
            f"Region: {report.region}",
            f"Incident Description: {report.description}",
            f"Attached Evidence Screenshots: {len(report.attachments_json)}",
            "Privacy Guarantee: No UPI PIN, OTP, net-banking password, or raw Aadhaar/PAN stored.",
        ]
    )

    return EvidencePackResponse(
        reference_code=ref,
        generated_at=now,
        helpline="1930" if channel == "cybercrime_1930" else "Sanchar Saathi Chakshu (Online)",
        portal_url=portal_url,
        report=out,
        checklist=steps,
        formatted_summary_text=summary,
    )
