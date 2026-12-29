# CanaryVault — Two-Way Banking Security & Self-Defending Data Platform

**CanaryVault** is a two-sided banking cybersecurity platform engineered for both **live hackathon demos** and **Final Year Engineering Projects**:

1. **Protects Everyday Citizens:** Stops UPI/QR scams, lookalike phishing links, fake bank calls, silent data leaks, and "digital arrest" video coercion *before* money is lost.
2. **Protects Banks & SOC Teams:** Plants watermarked **Canary Decoy honeytokens** inside non-core CRMs, loan spreadsheets, and vendor portals so silent insider breaches and ₹1 penny-drop test transfers trigger instant automated WebSocket lockdowns.

> **Critical Security Rule:** CanaryVault **NEVER** requests, accepts, transmits, or stores a user's **UPI PIN**, **net-banking password**, **OTP**, or **raw Aadhaar/PAN files**. Incoming API mutations carrying prohibited field names are rejected with HTTP `400` by middleware. App-lock PINs (`Normal` / `Panic`) exist strictly for CanaryVault's own vault screen.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Clients["Multi-Platform Clients"]
        Public["Public Portal\nNext.js 15 PWA\n/, /check, /radar, /report"]
        Vault["Citizen Web Vault\n/vault\nAliases, Score, Timeline, Passkey"]
        Bank["Bank Security SOC\n/bank\nWar Room, Decoys, Handshake, Mule Intel"]
        Demo["Hackathon Simulator\n/demo\n3 One-Click Live Triggers"]
        Mobile["Flutter Mobile App\nMaterial 3 + Riverpod\nQR Scan, Handshake, Silent Duress"]
    end

    subgraph Backend["Shared FastAPI Async Engine (/backend)"]
        Guard["Forbidden-Field Guard\n(Blocks UPI PIN / OTP / Aadhaar)"]
        REST["REST API (/api/v1/*)\nAuth, Scam Check, Radar, Reports,\nAliases, Bank SOC, Drills, Demo"]
        WS["Real-Time WebSocket Manager\n/ws/bank/war-room\n/ws/user/{user_id}"]
        Crypto["Crypto & Auth Core\nAES-256-GCM · HMAC-SHA256 (30s)\nJWT · bcrypt · WebAuthn"]
        Classifier["Hybrid Scam Classifier\nUPI/QR · Lookalike URL · SMS NLP\n+ Pluggable LLM Hook"]
    end

    subgraph Data["Storage & Ephemeral State (Zero-Docker Fallbacks)"]
        DB[("PostgreSQL 16 (asyncpg)\nauto-fallback: SQLite (aiosqlite)")]
        Cache[("Redis 7 (30s TTL / Challenges)\nauto-fallback: In-Memory TTL Dict")]
    end

    Public --> Guard
    Vault --> Guard
    Bank --> Guard
    Demo --> Guard
    Mobile --> Guard
    Guard --> REST
    REST --> Classifier
    REST --> Crypto
    REST --> DB
    REST --> Cache
    REST --> WS
    WS -. "TRIPWIRE_ALERT / DURESS_ALERT" .-> Bank
    WS -. "HANDSHAKE_CODE / ALIAS_LEAK" .-> Vault
    WS -. "HANDSHAKE_CODE / ALIAS_LEAK" .-> Mobile
```

---

## Database Schema (ER Diagram)

```mermaid
erDiagram
    USERS ||--o{ WEBAUTHN_CREDENTIALS : registers
    USERS ||--o{ TRUSTED_GUARDIANS : designates
    USERS ||--o{ BANK_ALIASES : owns
    USERS ||--o{ SCAM_CHECKS : runs
    USERS ||--o{ HANDSHAKE_SESSIONS : receives
    USERS ||--o{ DURESS_EVENTS : triggers
    USERS ||--o{ SCAM_DRILL_ATTEMPTS : submits
    USERS ||--o{ USER_TIMELINE_EVENTS : records
    BANK_ALIASES ||--o{ ALIAS_EVENTS : logs
    CANARY_DECOYS ||--o{ TRIPWIRE_ALERTS : triggers
    TRIPWIRE_ALERTS ||--o| DURESS_EVENTS : escalates
    SCAM_DRILL_QUESTIONS ||--o{ SCAM_DRILL_ATTEMPTS : grades

    USERS {
        string id PK
        string email UK
        string bank_customer_id UK
        string role "citizen | bank_agent | bank_admin"
        string app_lock_pin_hash "Vault gate only"
        string duress_pin_hash "Silent Panic PIN"
        int safety_score
        int xp_points
        int streak_days
    }
    BANK_ALIASES {
        string id PK
        string user_id FK
        string alias_email UK
        string bank_or_vendor
        string status "active | leaked | killed"
        int forwarded_count
        string leak_source
    }
    CANARY_DECOYS {
        string id PK
        string bank_name
        string decoy_name
        string watermarked_email UK
        string dummy_account_id_enc "AES-256-GCM"
        string target_system
        string table_name
        string status "armed | triggered | contained"
    }
    TRIPWIRE_ALERTS {
        string id PK
        string decoy_id FK
        string trigger_type "query | export | test_transfer_1inr | duress_escalation"
        string staff_id
        string api_key_masked
        string ip_address
        string status "active | contained"
    }
    HANDSHAKE_SESSIONS {
        string id PK
        string user_id FK
        string agent_id
        string reason
        string secret_seed_enc "AES-256-GCM"
        string current_code "6-digit HMAC-SHA256"
        string status "active | verified | expired"
        datetime expires_at
    }
    SCAM_REPORTS {
        string id PK
        string category
        string scammer_identifier
        bool money_lost
        float amount_inr
        string txn_ref
        string channel "chakshu | cybercrime_1930"
        int report_count
        string region
    }
    MULE_INTELLIGENCE {
        string id PK
        string upi_id UK
        int risk_score
        int reporting_banks_count
        string primary_bank
        string status "flagged | frozen | monitoring"
    }
```

---

## Monorepo Structure

```text
canaryvault/
├── docker-compose.yml        # Optional PostgreSQL 16 + Redis 7
├── .env.example              # Root env reference
├── backend/                  # FastAPI + SQLAlchemy Async + WebSockets + seed.py + pytest
├── web/                      # Next.js (App Router) + Tailwind v4 + Framer Motion + Recharts + PWA
└── mobile/                   # Flutter (Material 3) + Riverpod + Dio + WebSocket + QR Scanner
```

---

## Quick Local Setup (Zero Docker Required)

### 1. Backend (`/backend`)
Runs out of the box with **SQLite** + **in-memory TTL cache** and automatically seeds realistic Indian demo data on startup.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Optional: set DATABASE_URL / REDIS_URL for Postgres/Redis
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Interactive Swagger Docs:** `http://localhost:8000/docs`
- **Health & Fallback Mode Check:** `http://localhost:8000/api/v1/health`
- **Manual Idempotent Seed:** `python -m app.seed`
- **Run Tests:** `pytest -v`

#### Optional PostgreSQL + Redis Mode
```bash
docker compose up -d
# Then uncomment DATABASE_URL and REDIS_URL in backend/.env
```

---

### 2. Unified Website (`/web`)
```bash
cd web
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`:
- **`/`** — Public Landing Page + Above-the-fold Instant Scam Checker
- **`/check`** — UPI/Phone, SMS/WhatsApp, and URL Trust Score Analyzer
- **`/radar`** — Live India Scam Radar with category filters
- **`/report`** — Guided Sanchar Saathi Chakshu vs Printable `1930` / `cybercrime.gov.in` Evidence Pack
- **`/vault`** — Citizen Privacy Vault (Passkey / 1-Click Demo Login, Aliases, Safety Gauge, Timeline, Guardians)
- **`/bank`** — Bank Security SOC Portal (War Room, Canary Decoy Generator + CSV/JSON Export, Agent Handshake Console, Mule Intel Charts, API Logs)
- **`/demo`** — Live Attack vs. Defense Control Panel

---

### 3. Flutter Mobile App (`/mobile`)
```bash
cd mobile
flutter pub get
# Android emulator (auto-targets http://10.0.2.2:8000):
flutter run
# Desktop / Chrome / iOS simulator:
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000
# Physical phone on same Wi-Fi:
flutter run --dart-define=API_BASE_URL=http://<YOUR_LAPTOP_LAN_IP>:8000
```

- **Normal App-Lock PIN:** `1234` → Opens real CanaryVault Dashboard
- **Panic / Duress PIN:** `9999` → Opens calm fake `₹2,450.00` Savings Dashboard while **silently** alerting the Trusted Family Guardian and pushing a `DURESS_ALERT` to the Bank War Room (`/bank`)

---

## 3-Step Live Hackathon Demo Walkthrough

1. Open **3 browser tabs** (or side-by-side windows + mobile emulator):
   - Tab A: `http://localhost:3000/bank` → Click **Enter as SOC Admin — Vikram Rao (SOC-9001)**
   - Tab B: `http://localhost:3000/vault` → Click **1-Click Demo Login — Aarav Sharma (CV-HDFC-10482)**
   - Tab C: `http://localhost:3000/demo`
2. **Demo 1 — Insider Breach:** On `/demo`, click **Simulate ₹1 Canary Breach**. Switch to `/bank` to show the pulsing red Critical Tripwire Alert, exact Staff ID (`EMP-INSIDER-7741`), IP (`103.21.244.88`), masked API key, and table — then hit **Lock Compromised Session**.
3. **Demo 2 — Leaked Alias Scam Call:** On `/demo`, click **Simulate Leaked Alias Call**. Switch to `/vault` (or Flutter **Aliases** tab) to show the **CONFIRMED LEAK** badge naming the exact source bank and the drop in Safety Score — then activate the **1-Tap Kill Switch**.
4. **Demo 3 — Verified Bank Call:** On `/demo`, click **Simulate Verified Bank Call**. Watch the identical **30-second rotating 6-digit HMAC-SHA256 code** appear instantly on both `/bank` and `/vault` / Flutter Mobile App.
5. **Bonus — Anti-"Digital Arrest" Shield:** Lock the Flutter app and enter Panic PIN **`9999`**. Coercers see a calm `₹2,450.00` decoy balance, while `/bank` flashes a high-priority `DURESS_ALERT`.
6. Click **Reset Demo State** on `/demo` anytime to return to a clean baseline for the next judge.

---

## Demo Accounts (Synthetic Data Only)

| Role | Email | Customer / Staff ID | Vault Lock PIN |
|---|---|---|---|
| Citizen | `aarav.sharma@demo.canaryvault.in` | `CV-HDFC-10482` | `1234` (Normal) / `9999` (Panic) |
| Bank Support Agent | `priya.nair@hdfc.demo.canaryvault.in` | `AG-4412` | — |
| Bank SOC Admin | `soc.admin@hdfc.demo.canaryvault.in` | `SOC-9001` | — |
