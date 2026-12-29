"""Idempotent realistic Indian demo data seeder for CanaryVault."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import encrypt_secret, mask_account_id
from app.core.security import hash_secret
from app.database import get_session_factory, init_db
from app.models.alias import AliasEvent, BankAlias
from app.models.canary import BankApiLog, CanaryDecoy, TripwireAlert
from app.models.engagement import ScamDrillQuestion, UserTimelineEvent
from app.models.scam import MuleIntelligence, ScamCheck, ScamReport
from app.models.user import TrustedGuardian, User


async def seed_database(db: AsyncSession) -> None:
    """Populate realistic Indian cybersecurity demo data if not already seeded."""
    existing_users = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    if existing_users > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Users (App-lock PINs are strictly CanaryVault vault gate PINs, NEVER UPI/ATM PINs)
    citizen = User(
        email="aarav.sharma@demo.canaryvault.in",
        full_name="Aarav Sharma",
        bank_customer_id="CV-HDFC-10482",
        role="citizen",
        bank_name="HDFC Bank",
        password_hash=hash_secret("CanaryDemo@2026"),
        app_lock_pin_hash=hash_secret("1234"),
        duress_pin_hash=hash_secret("9999"),
        safety_score=90,
        xp_points=420,
        streak_days=5,
    )
    agent = User(
        email="priya.nair@hdfc.demo.canaryvault.in",
        full_name="Priya Nair",
        bank_customer_id="CV-AGT-4412",
        role="bank_agent",
        employee_id="AG-4412",
        department="Credit Card Fraud Ops",
        bank_name="HDFC Bank",
        password_hash=hash_secret("AgentDemo@2026"),
        safety_score=95,
    )
    admin = User(
        email="soc.admin@hdfc.demo.canaryvault.in",
        full_name="Vikram Rao",
        bank_customer_id="CV-SOC-9001",
        role="bank_admin",
        employee_id="SOC-9001",
        department="Cyber Defense Command",
        bank_name="HDFC Bank",
        password_hash=hash_secret("SocAdmin@2026"),
        safety_score=98,
    )
    db.add_all([citizen, agent, admin])
    await db.flush()

    # 2. Trusted Family Guardian
    db.add(
        TrustedGuardian(
            user_id=citizen.id,
            name="Meera Sharma",
            phone="+91-98204-55112",
            email="meera.sharma@example.com",
            relationship_label="Mother",
            is_primary=True,
        )
    )

    # 3. Bank Aliases (4 active so demo leak simulation picks one cleanly)
    aliases = [
        BankAlias(
            user_id=citizen.id,
            alias_email="hdfc.loan.8x9@canaryvault.in",
            bank_or_vendor="HDFC Bank",
            purpose="Home Loan Inquiry",
            status="active",
            forwarded_count=14,
            created_at=now - timedelta(days=42),
        ),
        BankAlias(
            user_id=citizen.id,
            alias_email="sbi.card.4k2@canaryvault.in",
            bank_or_vendor="SBI Card",
            purpose="Credit Card Statements",
            status="active",
            forwarded_count=29,
            created_at=now - timedelta(days=90),
        ),
        BankAlias(
            user_id=citizen.id,
            alias_email="icici.wealth.2m7@canaryvault.in",
            bank_or_vendor="ICICI Direct",
            purpose="Demat & Mutual Funds",
            status="active",
            forwarded_count=8,
            created_at=now - timedelta(days=27),
        ),
        BankAlias(
            user_id=citizen.id,
            alias_email="zerodha.ipo.9p1@canaryvault.in",
            bank_or_vendor="Zerodha",
            purpose="IPO Alerts & Notices",
            status="active",
            forwarded_count=11,
            created_at=now - timedelta(days=19),
        ),
    ]
    db.add_all(aliases)
    await db.flush()

    db.add(
        AliasEvent(
            alias_id=aliases[0].id,
            sender_hint="alerts@hdfcbank.net",
            channel="email",
            is_suspicious=False,
            summary="Routine home loan statement forwarded cleanly.",
            created_at=now - timedelta(days=2),
        )
    )

    # 4. Planted Canary Decoys (5 realistic Indian honeytokens)
    decoy_specs = [
        ("HDFC Bank", "Rohan Kulkarni", "rohan.k.cnr91@hdfc-canary.in", "+91-9000112201", "5010044219801", "Loan Origination CRM", "crm_loan_leads_q4", "cnr_hdfc...91a2"),
        ("SBI Card", "Ananya Iyer", "ananya.i.cnr44@sbicard-canary.in", "+91-9000112202", "4010088123402", "Card Vendor Portal", "vendor_card_dispatch", "cnr_sbic...44b7"),
        ("Axis Bank", "Siddharth Menon", "sid.m.cnr73@axis-canary.in", "+91-9000112203", "9180077234503", "KYC Staging Export", "staging_kyc_batch_nov", "cnr_axis...73c9"),
        ("ICICI Bank", "Kavya Deshmukh", "kavya.d.cnr18@icici-canary.in", "+91-9000112204", "0021099345604", "Collections Spreadsheet", "collections_followup_q4", "cnr_icic...18e1"),
        ("Kotak Mahindra", "Arjun Malhotra", "arjun.m.cnr65@kotak-canary.in", "+91-9000112205", "6611055456705", "Wealth Advisory API", "wealth_hni_export_api", "cnr_kotk...65f3"),
    ]
    decoys: list[CanaryDecoy] = []
    for bank, name, email, phone, acct, system, table, fp in decoy_specs:
        d = CanaryDecoy(
            bank_name=bank,
            decoy_name=name,
            watermarked_email=email,
            watermarked_phone=phone,
            dummy_account_id_enc=encrypt_secret(acct),
            dummy_account_masked=mask_account_id(acct),
            target_system=system,
            table_name=table,
            api_key_fingerprint=fp,
            status="armed",
            created_at=now - timedelta(days=15),
        )
        decoys.append(d)
    db.add_all(decoys)
    await db.flush()

    # 1 historical contained tripwire so the War Room timeline looks authentic immediately
    db.add(
        TripwireAlert(
            decoy_id=decoys[2].id,
            trigger_type="export",
            staff_id="VND-TMP-3091",
            api_key_masked="cv_vnd...3091",
            ip_address="49.36.112.14",
            table_name="staging_kyc_batch_nov",
            severity="critical",
            payload_json={"rows_exported": 1420, "reason": "Bulk CSV export outside business hours"},
            status="contained",
            contained_by="Vikram Rao (SOC-9001)",
            contained_at=now - timedelta(hours=14),
            created_at=now - timedelta(hours=14, minutes=2),
        )
    )

    # 5. Trending Indian Scam Reports (10 realistic reports)
    reports = [
        ScamReport(
            category="electricity",
            title="Fake BESCOM / MSEDCL Disconnection SMS",
            description="SMS threatens power disconnection at 9:30 PM tonight unless ₹10 bill update is paid via a fake APK or helpline number.",
            scammer_identifier="+91-9834120911",
            money_lost=False,
            channel="chakshu",
            report_count=48,
            region="Bengaluru & Pune",
            status="verified",
            created_at=now - timedelta(hours=5),
        ),
        ScamReport(
            category="digital_arrest",
            title="Fake CBI / Customs 'Digital Arrest' Video Call",
            description="Caller claims an illegal parcel containing narcotics was seized under your Aadhaar and keeps victims on Skype/WhatsApp demanding verification transfers.",
            scammer_identifier="cbi.verify.desk@ybl",
            money_lost=True,
            amount_inr=145000,
            txn_ref="435281992014",
            channel="cybercrime_1930",
            report_count=36,
            region="Mumbai & Delhi NCR",
            status="verified",
            created_at=now - timedelta(hours=11),
        ),
        ScamReport(
            category="kyc",
            title="Fake SBI YONO KYC Expiration Phishing Link",
            description="Urgent SMS pushes users to enter net-banking credentials on a lookalike domain (sbi-kyc-update.xyz).",
            scammer_identifier="http://sbi-kyc-update.xyz/login",
            money_lost=False,
            channel="chakshu",
            report_count=62,
            region="Pan-India",
            status="verified",
            created_at=now - timedelta(days=1),
        ),
        ScamReport(
            category="ipo",
            title="Fake Institutional IPO Allotment WhatsApp Group",
            description="Cloned brokerage admins promise 400% guaranteed IPO allotment returns and direct transfers to disposable UPI mule accounts.",
            scammer_identifier="ipo.allotment.desk@okaxis",
            money_lost=True,
            amount_inr=85000,
            txn_ref="435190884322",
            channel="cybercrime_1930",
            report_count=29,
            region="Ahmedabad & Mumbai",
            status="trending",
            created_at=now - timedelta(days=1, hours=6),
        ),
        ScamReport(
            category="qr",
            title="OLX Marketplace Reverse-Payment QR Trap",
            description="Fake Army buyer sends a UPI QR code claiming 'scan and enter PIN to receive ₹18,000 advance'.",
            scammer_identifier="olx.refund.help@ybl",
            money_lost=True,
            amount_inr=18000,
            txn_ref="435012773981",
            channel="cybercrime_1930",
            report_count=41,
            region="Hyderabad",
            status="verified",
            created_at=now - timedelta(days=2),
        ),
        ScamReport(
            category="courier",
            title="Fake FedEx Customs Clearance Fee Call",
            description="IVR voice blast warns parcel stuck at Mumbai customs and connects to fake police officer.",
            scammer_identifier="+91-7710294482",
            money_lost=False,
            channel="chakshu",
            report_count=23,
            region="Chennai & Bengaluru",
            status="trending",
            created_at=now - timedelta(days=2, hours=9),
        ),
        ScamReport(
            category="job",
            title="Telegram YouTube-Like Part-Time Task Scam",
            description="Pays ₹150 initially to build trust, then locks 'prepaid merchant tasks' requiring ₹50,000+ deposits.",
            scammer_identifier="task.reward.9921@ibl",
            money_lost=True,
            amount_inr=54000,
            txn_ref="434982110443",
            channel="cybercrime_1930",
            report_count=33,
            region="Jaipur & Indore",
            status="trending",
            created_at=now - timedelta(days=3),
        ),
        ScamReport(
            category="kyc",
            title="Fake HDFC Credit Card Reward Points Expiry",
            description="Lookalike portal hdfc-reward-claim.top asks users to install a malicious .apk to redeem ₹9,800 points.",
            scammer_identifier="https://hdfc-reward-claim.top",
            money_lost=False,
            channel="chakshu",
            report_count=19,
            region="Delhi NCR",
            status="verified",
            created_at=now - timedelta(days=3, hours=12),
        ),
        ScamReport(
            category="kyc",
            title="Cloned NPCI Helpline Support Number",
            description="Top fake search-engine result directs frustrated UPI users to call a number that asks for AnyDesk.",
            scammer_identifier="npci.helpline.care@paytm",
            money_lost=False,
            channel="chakshu",
            report_count=16,
            region="Kolkata",
            status="trending",
            created_at=now - timedelta(days=4),
        ),
        ScamReport(
            category="electricity",
            title="Fake FASTag Blacklist Renewal SMS",
            description="Shortened URL claims vehicle FASTag will be blacklisted in 2 hours and charges fake ₹499 renewal.",
            scammer_identifier="fastag.kyc.update@axl",
            money_lost=False,
            channel="chakshu",
            report_count=27,
            region="Pan-India",
            status="trending",
            created_at=now - timedelta(days=5),
        ),
    ]
    db.add_all(reports)

    # 6. Mule Intelligence Feed (8 flagged mule UPI IDs)
    mules = [
        ("cbi.verify.desk@ybl", 97, "digital_arrest", 5, "HDFC Bank", "Delhi NCR", 36, "frozen"),
        ("kyc.help.hdfc99@okaxis", 93, "kyc", 4, "HDFC Bank", "Mumbai", 22, "flagged"),
        ("ipo.allotment.desk@okaxis", 91, "ipo", 4, "Axis Bank", "Ahmedabad", 29, "flagged"),
        ("olx.refund.help@ybl", 89, "qr", 3, "SBI", "Hyderabad", 41, "frozen"),
        ("task.reward.9921@ibl", 86, "job", 3, "ICICI Bank", "Jaipur", 33, "flagged"),
        ("npci.helpline.care@paytm", 90, "kyc", 5, "Kotak Mahindra", "Kolkata", 16, "frozen"),
        ("fastag.kyc.update@axl", 81, "electricity", 2, "Axis Bank", "Pune", 27, "monitoring"),
        ("test.verify9981@ybl", 88, "insider_probe", 2, "HDFC Bank", "Bengaluru", 6, "flagged"),
    ]
    for idx, (upi, score, cat, banks, pbank, region, cnt, status) in enumerate(mules):
        db.add(
            MuleIntelligence(
                upi_id=upi,
                risk_score=score,
                category=cat,
                reporting_banks_count=banks,
                primary_bank=pbank,
                region=region,
                report_count=cnt,
                status=status,
                last_seen_at=now - timedelta(hours=idx * 5 + 1),
            )
        )

    # 7. Scam Drill Quiz Questions (5 realistic Indian scenarios)
    drills = [
        ScamDrillQuestion(
            category="electricity",
            scenario_title="9:30 PM Electricity Disconnection Alert",
            prompt_text="You receive this SMS at 6:15 PM. What is the safest immediate action?",
            channel_preview={
                "type": "SMS",
                "sender": "VK-MSEDCL-INFO",
                "message": "Dear Consumer, your electricity power will be disconnected tonight at 9:30 PM due to unpaid last month bill. Immediately call Officer 98341-20911.",
            },
            options_json=[
                "Call the number right away and install their bill-update APK.",
                "Pay ₹10 via UPI to confirm your meter is active.",
                "Ignore the SMS number, verify directly in the official utility app, and report on Chakshu.",
                "Forward the SMS to friends asking them to call for you.",
            ],
            correct_index=2,
            explanation="Electricity boards never send personal mobile numbers threatening same-night disconnection. Always check directly in the official utility app or BBPS portal and report on Sanchar Saathi Chakshu.",
            xp_reward=60,
            difficulty="easy",
        ),
        ScamDrillQuestion(
            category="qr",
            scenario_title="Marketplace Buyer Sends a QR Code",
            prompt_text="A buyer on OLX agrees to pay ₹15,000 for your sofa and sends a QR code asking you to enter your UPI PIN to 'receive the advance'. What should you do?",
            channel_preview={
                "type": "WhatsApp",
                "sender": "Capt. Rajesh (Buyer)",
                "message": "Scan this Army portal QR and enter your UPI PIN to credit ₹15,000 directly into your bank.",
            },
            options_json=[
                "Scan it and enter the PIN because the message says 'credit'.",
                "Refuse immediately — entering a UPI PIN ALWAYS sends money out, never receives it.",
                "Try entering ₹1 first to test if money comes in.",
                "Send your bank passbook photo instead.",
            ],
            correct_index=1,
            explanation="This is the classic reverse-payment QR trap. On UPI, scanning a QR code and entering your PIN only authorizes an outgoing debit — never an incoming credit.",
            xp_reward=50,
            difficulty="easy",
        ),
        ScamDrillQuestion(
            category="kyc",
            scenario_title="Urgent Fake KYC Link",
            prompt_text="Which detail instantly proves this link is a phishing clone?",
            channel_preview={
                "type": "SMS",
                "sender": "+91-91204-88210",
                "message": "SBI Alert: YONO KYC suspended! Update PAN within 2 hrs: http://sbi-kyc-update.xyz/login",
            },
            options_json=[
                "It uses a short countdown ('within 2 hrs') + unencrypted HTTP + lookalike '.xyz' domain.",
                "Banks send messages in the afternoon.",
                "It mentions the word YONO.",
                "Nothing — it looks like a normal banking link.",
            ],
            correct_index=0,
            explanation="Official SBI web banking only runs over HTTPS on verified domains like onlinesbi.sbi or sbi.co.in — never on HTTP or throwaway .xyz domains sent from personal mobile numbers.",
            xp_reward=60,
            difficulty="medium",
        ),
        ScamDrillQuestion(
            category="digital_arrest",
            scenario_title="Fake CBI 'Digital Arrest' Video Call",
            prompt_text="A caller in a police uniform on WhatsApp video claims an illegal parcel was found in your name and orders you not to hang up while opening your banking app. What do you do?",
            channel_preview={
                "type": "Video Call",
                "sender": "CBI Cyber Cell (+91-77102-94482)",
                "message": "Stay on camera under Digital Arrest. Transfer refundable surety amount to RBI verification account now.",
            },
            options_json=[
                "Stay silent on camera and transfer the surety money to clear your name.",
                "Hang up (or unlock CanaryVault with your Panic PIN to trigger Silent Duress Mode), alert family, and call 1930.",
                "Share your bank balance screenshot to prove innocence.",
                "Turn on screen-sharing so the officer can inspect your apps.",
            ],
            correct_index=1,
            explanation="'Digital Arrest' does not exist in Indian law. CBI, Police, Customs, and RBI never interrogate citizens over video calls or ask for refundable 'verification' transfers.",
            xp_reward=75,
            difficulty="hard",
        ),
        ScamDrillQuestion(
            category="kyc",
            scenario_title="Unsolicited Bank Verification Call",
            prompt_text="Someone calls claiming to be from HDFC Credit Card Fraud Ops. How does CanaryVault prove whether the call is genuinely from your bank?",
            channel_preview={
                "type": "Phone Call",
                "sender": "Unknown (+91-22-XXXX-9910)",
                "message": "Hello sir, we noticed a ₹48,000 transaction. Let me verify your card by checking the code.",
            },
            options_json=[
                "Trust them if they know your full name and phone number.",
                "Read out the SMS OTP they just triggered.",
                "Open CanaryVault Mutual Handshake — if there is no live 30-second 6-digit code matching the caller, hang up immediately.",
                "Call back on any number they dictate over the line.",
            ],
            correct_index=2,
            explanation="Leaked names and numbers are easy for scammers to buy. Only a live, bank-signed 30-second Mutual Handshake code inside your CanaryVault app confirms a real agent call.",
            xp_reward=60,
            difficulty="medium",
        ),
    ]
    db.add_all(drills)

    # 8. Sample Scam Checks & User Timeline Events
    db.add_all(
        [
            ScamCheck(
                user_id=citizen.id,
                input_type="upi",
                input_value_masked="kyc.help.hdfc99@okaxis",
                input_hash="seed_hash_1",
                trust_score=12,
                risk_level="red",
                category="kyc",
                reasons_json=["Flagged by 4 banks as a suspected mule account.", "Suspicious keyword 'kyc' in UPI handle."],
                created_at=now - timedelta(hours=18),
            ),
            ScamCheck(
                user_id=citizen.id,
                input_type="url",
                input_value_masked="https://www.hdfcbank.com",
                input_hash="seed_hash_2",
                trust_score=96,
                risk_level="green",
                category="general",
                reasons_json=["Domain www.hdfcbank.com matches an official verified banking suffix."],
                created_at=now - timedelta(days=1),
            ),
            ScamCheck(
                user_id=citizen.id,
                input_type="sms",
                input_value_masked="URGENT: Electricity power will be cut tonight...",
                input_hash="seed_hash_3",
                trust_score=18,
                risk_level="red",
                category="electricity",
                reasons_json=["Fake electricity disconnection scare pattern detected.", "Urgency coercion language found."],
                created_at=now - timedelta(days=2),
            ),
        ]
    )

    db.add_all(
        [
            UserTimelineEvent(
                user_id=citizen.id,
                event_type="scam_blocked",
                title="Blocked suspicious UPI mule account",
                description="Pre-payment scan flagged kyc.help.hdfc99@okaxis (Trust Score 12/100) before any payment was initiated.",
                severity="caution",
                created_at=now - timedelta(hours=18),
            ),
            UserTimelineEvent(
                user_id=citizen.id,
                event_type="drill_completed",
                title="Completed Weekly Scam Drill (+60 XP)",
                description="Aced the 'Reverse-Payment QR Trap' micro-drill. Current streak: 5 days.",
                severity="safe",
                created_at=now - timedelta(days=1, hours=4),
            ),
            UserTimelineEvent(
                user_id=citizen.id,
                event_type="alias_created",
                title="Created isolated alias for Zerodha IPO",
                description="zerodha.ipo.9p1@canaryvault.in is actively shielding your real email.",
                severity="info",
                created_at=now - timedelta(days=19),
            ),
        ]
    )

    # 9. Sample Bank API & Webhook Logs
    log_entries = [
        ("POST", "/api/v1/bank/decoys", "cnr_hdfc...91a2", 201, "CANARY_PLANTED", 14, "Planted canary decoy 'Rohan Kulkarni' in crm_loan_leads_q4."),
        ("POST", "/api/v1/bank/decoys", "cnr_sbic...44b7", 201, "CANARY_PLANTED", 12, "Planted canary decoy 'Ananya Iyer' in vendor_card_dispatch."),
        ("POST", "/webhooks/canary/tripwire", "cv_vnd...3091", 200, "TRIPWIRE_TRIGGERED", 9, "Bulk CSV export hit staging_kyc_batch_nov from 49.36.112.14."),
        ("POST", "/api/v1/bank/tripwires/contain", "cv_soc...9001", 200, "SESSION_LOCKED", 11, "Contained compromised vendor session VND-TMP-3091."),
        ("POST", "/api/v1/bank/handshakes", "cv_agt...4412", 201, "HANDSHAKE_ISSUED", 15, "Routine test Mutual Handshake rotated & expired cleanly."),
        ("GET", "/api/v1/bank/mule-intel", "cv_fed...sync", 200, "MULE_FEED_SYNC", 23, "Cross-bank NPCI consortium feed synced 8 mule UPI indicators."),
    ]
    for i, (method, ep, key, status, ev_type, lat, summary) in enumerate(log_entries):
        db.add(
            BankApiLog(
                method=method,
                endpoint=ep,
                api_key_masked=key,
                status_code=status,
                event_type=ev_type,
                latency_ms=lat,
                payload_summary=summary,
                created_at=now - timedelta(hours=i * 3 + 1),
            )
        )

    await db.commit()


async def main() -> None:
    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
    print("CanaryVault seed completed cleanly.")


if __name__ == "__main__":
    asyncio.run(main())
