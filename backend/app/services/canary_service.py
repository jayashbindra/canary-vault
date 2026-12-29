"""Canary Decoy (Honeytoken) engine, tripwire firing, export, and session containment."""

from __future__ import annotations

import csv
import io
import json
import secrets
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import encrypt_secret, mask_account_id, mask_api_key
from app.core.ws_manager import ws_manager
from app.models.canary import BankApiLog, CanaryDecoy, TripwireAlert

_FIRST_NAMES = [
    "Rohan",
    "Ananya",
    "Vikram",
    "Sneha",
    "Arjun",
    "Kavya",
    "Siddharth",
    "Neha",
    "Rajesh",
    "Pooja",
]
_LAST_NAMES = [
    "Kulkarni",
    "Deshmukh",
    "Iyer",
    "Menon",
    "Malhotra",
    "Joshi",
    "Reddy",
    "Chatterjee",
    "Verma",
    "Bhat",
]


async def create_canary_decoy(
    db: AsyncSession,
    bank_name: str,
    target_system: str,
    table_name: str,
) -> CanaryDecoy:
    name = f"{secrets.choice(_FIRST_NAMES)} {secrets.choice(_LAST_NAMES)}"
    tag = secrets.token_hex(2)
    slug = name.lower().replace(" ", ".")
    bank_slug = bank_name.lower().split()[0]
    email = f"{slug}.cnr.{tag}@{bank_slug}-canary.in"
    phone = f"+91-9000{secrets.randbelow(900000) + 100000}"
    raw_acct = f"5010{secrets.randbelow(89999999) + 10000000}"
    api_fp = f"cnr_{secrets.token_hex(4)}...{secrets.token_hex(2)}"

    decoy = CanaryDecoy(
        bank_name=bank_name,
        decoy_name=name,
        watermarked_email=email,
        watermarked_phone=phone,
        dummy_account_id_enc=encrypt_secret(raw_acct),
        dummy_account_masked=mask_account_id(raw_acct),
        target_system=target_system,
        table_name=table_name,
        api_key_fingerprint=api_fp,
        status="armed",
    )
    db.add(decoy)
    db.add(
        BankApiLog(
            method="POST",
            endpoint="/api/v1/bank/decoys",
            api_key_masked=api_fp,
            status_code=201,
            event_type="CANARY_PLANTED",
            latency_ms=14,
            payload_summary=f"Planted canary decoy '{name}' into {target_system} ({table_name}).",
        )
    )
    await db.commit()
    await db.refresh(decoy)
    return decoy


def export_decoys_payload(decoys: list[CanaryDecoy], fmt: str) -> tuple[str, str, str]:
    """Return (content, media_type, filename) for CSV or JSON decoy planting export."""
    records = [
        {
            "id": d.id,
            "bank_name": d.bank_name,
            "full_name": d.decoy_name,
            "email": d.watermarked_email,
            "phone": d.watermarked_phone,
            "account_id_masked": d.dummy_account_masked,
            "target_system": d.target_system,
            "table_name": d.table_name,
            "canary_watermark_fingerprint": d.api_key_fingerprint,
            "status": d.status,
            "created_at": d.created_at.isoformat(),
        }
        for d in decoys
    ]
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(records[0].keys()) if records else ["id"])
        writer.writeheader()
        writer.writerows(records)
        return buf.getvalue(), "text/csv", "canaryvault_decoys.csv"
    return json.dumps(records, indent=2), "application/json", "canaryvault_decoys.json"


async def fire_tripwire(
    db: AsyncSession,
    decoy: CanaryDecoy | None,
    trigger_type: str,
    staff_id: str,
    raw_api_key: str,
    ip_address: str,
    table_name: str,
    severity: str = "critical",
    payload: dict[str, Any] | None = None,
) -> tuple[TripwireAlert, int]:
    now = datetime.now(timezone.utc)
    if decoy is not None:
        decoy.status = "triggered"
        decoy.last_triggered_at = now

    masked_key = mask_api_key(raw_api_key)
    alert = TripwireAlert(
        decoy_id=decoy.id if decoy else None,
        trigger_type=trigger_type,
        staff_id=staff_id,
        api_key_masked=masked_key,
        ip_address=ip_address,
        table_name=table_name,
        severity=severity,
        payload_json=payload or {},
        status="active",
    )
    api_log = BankApiLog(
        method="POST",
        endpoint="/webhooks/canary/tripwire",
        api_key_masked=masked_key,
        status_code=200,
        event_type="TRIPWIRE_TRIGGERED",
        latency_ms=9,
        payload_summary=f"{trigger_type} hit on {table_name} by {staff_id} ({ip_address}).",
    )
    db.add(alert)
    db.add(api_log)
    await db.commit()
    await db.refresh(alert)
    await db.refresh(api_log)

    event_payload = {
        "id": alert.id,
        "decoy_id": alert.decoy_id,
        "decoy_name": decoy.decoy_name if decoy else "Citizen Safety Escalation",
        "trigger_type": alert.trigger_type,
        "staff_id": alert.staff_id,
        "api_key_masked": alert.api_key_masked,
        "ip_address": alert.ip_address,
        "table_name": alert.table_name,
        "severity": alert.severity,
        "payload_json": alert.payload_json,
        "status": alert.status,
        "created_at": alert.created_at.isoformat(),
    }
    event_name = "DURESS_ALERT" if trigger_type == "duress_escalation" else "TRIPWIRE_ALERT"
    sent = await ws_manager.broadcast_bank(event_name, event_payload)
    await ws_manager.broadcast_bank(
        "API_LOG_CREATED",
        {
            "id": api_log.id,
            "method": api_log.method,
            "endpoint": api_log.endpoint,
            "api_key_masked": api_log.api_key_masked,
            "status_code": api_log.status_code,
            "event_type": api_log.event_type,
            "latency_ms": api_log.latency_ms,
            "payload_summary": api_log.payload_summary,
            "created_at": api_log.created_at.isoformat(),
        },
    )
    return alert, sent


async def contain_tripwire(
    db: AsyncSession,
    alert: TripwireAlert,
    decoy: CanaryDecoy | None,
    actor_name: str,
) -> tuple[TripwireAlert, int]:
    now = datetime.now(timezone.utc)
    alert.status = "contained"
    alert.contained_by = actor_name
    alert.contained_at = now
    if decoy is not None:
        decoy.status = "contained"

    api_log = BankApiLog(
        method="POST",
        endpoint=f"/api/v1/bank/tripwires/{alert.id}/contain",
        api_key_masked=alert.api_key_masked,
        status_code=200,
        event_type="SESSION_LOCKED",
        latency_ms=11,
        payload_summary=f"Locked compromised session for {alert.staff_id} (contained by {actor_name}).",
    )
    db.add(api_log)
    await db.commit()
    await db.refresh(alert)

    sent = await ws_manager.broadcast_bank(
        "SESSION_CONTAINED",
        {
            "id": alert.id,
            "decoy_id": alert.decoy_id,
            "staff_id": alert.staff_id,
            "status": alert.status,
            "contained_by": alert.contained_by,
            "contained_at": now.isoformat(),
        },
    )
    return alert, sent
