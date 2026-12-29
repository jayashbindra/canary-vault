"""Tests for hybrid rule + NLP/heuristic scam classifier accuracy."""

from __future__ import annotations


def test_health_and_openapi(app_client):
    h = app_client.get("/api/v1/health")
    assert h.status_code == 200
    data = h.json()
    assert data["status"] == "ok"
    assert data["database_mode"] == "sqlite"
    assert data["cache_mode"] == "memory"

    schema = app_client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/api/v1/scam-check" in paths
    assert "/api/v1/bank/decoys" in paths
    assert "/api/v1/demo/simulate/insider-breach" in paths


def test_scam_classifier_green_yellow_red(app_client):
    # Safe official URL -> Green
    green = app_client.post(
        "/api/v1/scam-check",
        json={"input_type": "url", "value": "https://www.hdfcbank.com"},
    )
    assert green.status_code == 200
    assert green.json()["risk_level"] == "green"
    assert green.json()["trust_score"] >= 75

    # Shortened URL -> Yellow caution
    yellow = app_client.post(
        "/api/v1/scam-check",
        json={"input_type": "url", "value": "https://bit.ly/something-new"},
    )
    assert yellow.status_code == 200
    assert yellow.json()["risk_level"] in ("yellow", "red")

    # Reported mule UPI -> Red with cross-bank count reason
    red_upi = app_client.post(
        "/api/v1/scam-check",
        json={"input_type": "upi", "value": "kyc.help.hdfc99@okaxis"},
    )
    assert red_upi.status_code == 200
    r = red_upi.json()
    assert r["risk_level"] == "red"
    assert r["trust_score"] < 45
    assert any("mule" in reason.lower() or "kyc" in reason.lower() for reason in r["reasons"])

    # Digital Arrest SMS -> Red
    red_sms = app_client.post(
        "/api/v1/scam-check",
        json={
            "input_type": "sms",
            "value": "CBI officer warning: You are under Digital Arrest. Transfer within 2 hours via AnyDesk.",
        },
    )
    assert red_sms.status_code == 200
    assert red_sms.json()["risk_level"] == "red"
    assert red_sms.json()["category"] == "digital_arrest"

    # Reverse-payment QR payload -> Red
    red_qr = app_client.post(
        "/api/v1/scam-check",
        json={
            "input_type": "qr",
            "value": "upi://pay?pa=olx.refund.help@ybl&pn=Buyer&am=15000&tn=receive%20refund",
        },
    )
    assert red_qr.status_code == 200
    assert red_qr.json()["risk_level"] == "red"


def test_public_stats_radar_and_reports(app_client):
    stats = app_client.get("/api/v1/scam-check/stats")
    assert stats.status_code == 200
    assert stats.json()["active_decoys"] == 5

    radar = app_client.get("/api/v1/radar")
    assert radar.status_code == 200
    assert len(radar.json()) == 10

    filtered = app_client.get("/api/v1/radar?category=digital_arrest")
    assert filtered.status_code == 200
    assert len(filtered.json()) >= 1

    # No money lost -> Chakshu
    r_no = app_client.post(
        "/api/v1/reports",
        json={
            "category": "electricity",
            "title": "Fake power bill text",
            "description": "Threatened power cut at 9:30 PM from personal mobile.",
            "scammer_identifier": "+91-9988776655",
            "money_lost": False,
        },
    )
    assert r_no.status_code == 201
    assert r_no.json()["recommended_channel"] == "chakshu"

    # Money lost -> 1930 evidence pack
    r_yes = app_client.post(
        "/api/v1/reports",
        json={
            "category": "ipo",
            "title": "Fake IPO group transfer",
            "description": "Transferred funds to mule account after WhatsApp pitch.",
            "scammer_identifier": "fake.ipo@okaxis",
            "money_lost": True,
            "amount_inr": 25000,
            "txn_ref": "UTR9988776655",
            "region": "Pune",
        },
    )
    assert r_yes.status_code == 201
    report_id = r_yes.json()["report"]["id"]
    assert r_yes.json()["recommended_channel"] == "cybercrime_1930"

    pack = app_client.get(f"/api/v1/reports/{report_id}/evidence-pack")
    assert pack.status_code == 200
    assert "UTR9988776655" in pack.json()["formatted_summary_text"]

    # Refuse Aadhaar upload filename
    refused = app_client.post(
        "/api/v1/reports/upload-evidence",
        files={"file": ("my_aadhaar_front.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert refused.status_code == 400

    # Accept regular scam screenshot PNG
    accepted = app_client.post(
        "/api/v1/reports/upload-evidence",
        files={"file": ("scam_sms.png", b"\x89PNG\r\n\x1a\nfakebytes", "image/png")},
    )
    assert accepted.status_code == 200
    assert accepted.json()["file_id"]
