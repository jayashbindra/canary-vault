"""Tests for Bank Security Portal, Canary Decoys, CSV/JSON export, RBAC, and all 3 Demo Scenarios over WebSockets."""

from __future__ import annotations

from tests.conftest import login_as


def test_bank_rbac_decoys_and_export(app_client):
    citizen_headers, _ = login_as(app_client, "citizen")
    admin_headers, _ = login_as(app_client, "bank_admin")

    # Citizen must not access bank SOC endpoints
    denied = app_client.get("/api/v1/bank/decoys", headers=citizen_headers)
    assert denied.status_code == 403

    # Admin creates decoy and exports CSV + JSON
    created = app_client.post(
        "/api/v1/bank/decoys",
        headers=admin_headers,
        json={
            "bank_name": "HDFC Bank",
            "target_system": "Test CRM",
            "table_name": "crm_test_q4",
        },
    )
    assert created.status_code == 201
    assert created.json()["status"] == "armed"

    exp_csv = app_client.get("/api/v1/bank/decoys/export?format=csv", headers=admin_headers)
    assert exp_csv.status_code == 200
    assert "text/csv" in exp_csv.headers["content-type"]
    assert "crm_test_q4" in exp_csv.text

    exp_json = app_client.get("/api/v1/bank/decoys/export?format=json", headers=admin_headers)
    assert exp_json.status_code == 200
    assert len(exp_json.json()) >= 6

    mule = app_client.get("/api/v1/bank/mule-intel", headers=admin_headers)
    assert mule.status_code == 200
    assert len(mule.json()["entries"]) == 8
    assert len(mule.json()["weekly_trend"]) == 7

    logs = app_client.get("/api/v1/bank/logs", headers=admin_headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 6


def test_three_live_demo_scenarios_and_reset(app_client):
    citizen_headers, citizen = login_as(app_client, "citizen")
    admin_headers, _ = login_as(app_client, "bank_admin")

    with app_client.websocket_connect("/ws/bank/war-room") as ws_bank, app_client.websocket_connect(
        f"/ws/user/{citizen['id']}"
    ) as ws_user:
        assert ws_bank.receive_json()["event"] == "CONNECTED"
        assert ws_user.receive_json()["event"] == "CONNECTED"

        # Scenario 1: Insider Breach (₹1 Canary Transfer)
        s1 = app_client.post("/api/v1/demo/simulate/insider-breach")
        assert s1.status_code == 200
        alert_id = s1.json()["event_id"]

        bank_ev = ws_bank.receive_json()
        assert bank_ev["event"] == "TRIPWIRE_ALERT"
        assert bank_ev["data"]["trigger_type"] == "test_transfer_1inr"
        # Consume accompanying API_LOG_CREATED event
        log_ev = ws_bank.receive_json()
        assert log_ev["event"] == "API_LOG_CREATED"

        # 1-Click Containment
        contain = app_client.post(f"/api/v1/bank/tripwires/{alert_id}/contain", headers=admin_headers)
        assert contain.status_code == 200
        assert contain.json()["status"] == "contained"
        contained_ev = ws_bank.receive_json()
        assert contained_ev["event"] == "SESSION_CONTAINED"

        # Scenario 2: Leaked Alias Scam Call
        s2 = app_client.post("/api/v1/demo/simulate/alias-leak")
        assert s2.status_code == 200
        user_leak_ev = ws_user.receive_json()
        assert user_leak_ev["event"] == "ALIAS_LEAK_CONFIRMED"
        assert user_leak_ev["data"]["leak_source"]
        # Consume safety score update
        assert ws_user.receive_json()["event"] == "SAFETY_SCORE_UPDATED"
        # Consume bank-side leak report
        assert ws_bank.receive_json()["event"] == "ALIAS_LEAK_REPORTED"

        # Scenario 3: Verified Bank Agent Call (30s Mutual Handshake)
        s3 = app_client.post("/api/v1/demo/simulate/bank-call")
        assert s3.status_code == 200
        code = s3.json()["details"]["current_code"]
        assert len(code) == 6 and code.isdigit()

        hs_user_ev = ws_user.receive_json()
        assert hs_user_ev["event"] == "HANDSHAKE_CODE"
        assert hs_user_ev["data"]["current_code"] == code

        hs_bank_ev = ws_bank.receive_json()
        assert hs_bank_ev["event"] == "HANDSHAKE_TRIGGERED"
        assert hs_bank_ev["data"]["current_code"] == code

        # Polling fallback matches WS code
        poll = app_client.get("/api/v1/handshakes/active", headers=citizen_headers)
        assert poll.status_code == 200
        assert poll.json()["current_code"] == code

        # Reset demo state cleanly
        rst = app_client.post("/api/v1/demo/reset")
        assert rst.status_code == 200
        assert app_client.get("/api/v1/handshakes/active", headers=citizen_headers).json() is None
