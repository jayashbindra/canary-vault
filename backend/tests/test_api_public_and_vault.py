"""Tests for Vault, Aliases, Guardians, Passkey flow, Drills, and Silent Duress PIN."""

from __future__ import annotations

from tests.conftest import login_as


def test_vault_aliases_guardians_and_drills(app_client):
    headers, user = login_as(app_client, "citizen")
    assert user["bank_customer_id"] == "CV-HDFC-10482"

    # Overview
    ov = app_client.get("/api/v1/vault/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["active_aliases"] == 4
    assert ov.json()["safety_score"] >= 70

    # Create alias & kill it
    created = app_client.post(
        "/api/v1/aliases",
        headers=headers,
        json={"bank_or_vendor": "Axis Bank", "purpose": "Car Loan"},
    )
    assert created.status_code == 201
    alias = created.json()
    assert alias["alias_email"].endswith("@canaryvault.in")

    killed = app_client.post(f"/api/v1/aliases/{alias['id']}/kill", headers=headers)
    assert killed.status_code == 200
    assert killed.json()["status"] == "killed"

    # Guardian CRUD
    g_add = app_client.post(
        "/api/v1/guardians",
        headers=headers,
        json={
            "name": "Ramesh Sharma",
            "phone": "+91-98204-55119",
            "email": "ramesh@example.com",
            "relationship_label": "Father",
        },
    )
    assert g_add.status_code == 201
    gid = g_add.json()["id"]
    g_del = app_client.delete(f"/api/v1/guardians/{gid}", headers=headers)
    assert g_del.status_code == 200

    # Scam drills
    drills = app_client.get("/api/v1/drills", headers=headers)
    assert drills.status_code == 200
    q_list = drills.json()["questions"]
    assert len(q_list) == 5

    ans = app_client.post(
        f"/api/v1/drills/{q_list[0]['id']}/answer",
        headers=headers,
        json={"selected_index": 2},
    )
    assert ans.status_code == 200
    assert ans.json()["is_correct"] is True
    assert ans.json()["xp_earned"] > 0


def test_passkey_challenge_and_simulated_login(app_client):
    headers, _ = login_as(app_client, "citizen")
    reg_opts = app_client.post("/api/v1/auth/passkey/register/options", headers=headers)
    assert reg_opts.status_code == 200
    challenge = reg_opts.json()["options"]["challenge"]

    reg_ver = app_client.post(
        "/api/v1/auth/passkey/register/verify",
        headers=headers,
        json={
            "challenge": challenge,
            "credential_id": "cred_demo_key_001",
            "public_key": "mock_pub_key_base64",
            "device_label": "Demo MacBook TouchID",
        },
    )
    assert reg_ver.status_code == 200
    assert reg_ver.json()["registered"] is True

    login_opts = app_client.post(
        "/api/v1/auth/passkey/login/options",
        json={"email": "aarav.sharma@demo.canaryvault.in"},
    )
    login_challenge = login_opts.json()["options"]["challenge"]

    login_ver = app_client.post(
        "/api/v1/auth/passkey/login/verify",
        json={"challenge": login_challenge, "credential_id": "cred_demo_key_001"},
    )
    assert login_ver.status_code == 200
    assert "access_token" in login_ver.json()


def test_pin_normal_vs_silent_duress_broadcast(app_client):
    citizen_headers, _ = login_as(app_client, "citizen")
    admin_headers, _ = login_as(app_client, "bank_admin")

    normal = app_client.post(
        "/api/v1/auth/verify-pin",
        headers=citizen_headers,
        json={"pin": "1234", "client_platform": "mobile"},
    )
    assert normal.status_code == 200
    assert normal.json()["mode"] == "vault"

    with app_client.websocket_connect("/ws/bank/war-room") as ws_bank:
        connected = ws_bank.receive_json()
        assert connected["event"] == "CONNECTED"

        panic = app_client.post(
            "/api/v1/auth/verify-pin",
            headers=citizen_headers,
            json={"pin": "9999", "client_platform": "mobile"},
        )
        assert panic.status_code == 200
        assert panic.json()["mode"] == "decoy"
        assert panic.json()["unlocked"] is True

        msg = ws_bank.receive_json()
        assert msg["event"] == "DURESS_ALERT"
        assert msg["data"]["trigger_type"] == "duress_escalation"

    # Confirm event logged for bank SOC
    events = app_client.get("/api/v1/duress/events", headers=admin_headers)
    assert events.status_code == 200
    assert len(events.json()) >= 1
