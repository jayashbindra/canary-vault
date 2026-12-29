"""Hybrid rule-based + NLP/heuristic scam classifier with pluggable LLM hook."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import parse_qs, urlparse

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.scam import MuleIntelligence, ScamReport

# Official Indian banking & regulatory domains for lookalike/edit-distance detection.
PROTECTED_BRANDS: tuple[str, ...] = (
    "hdfcbank",
    "onlinesbi",
    "icicibank",
    "axisbank",
    "kotak",
    "pnbindia",
    "bankofbaroda",
    "npci",
    "rbi",
    "paytm",
    "phonepe",
    "sancharsaathi",
    "cybercrime",
    "incometax",
)

OFFICIAL_SUFFIXES: tuple[str, ...] = (
    "hdfcbank.com",
    "onlinesbi.sbi",
    "sbi.co.in",
    "icicibank.com",
    "axisbank.com",
    "kotak.com",
    "npci.org.in",
    "rbi.org.in",
    "sancharsaathi.gov.in",
    "cybercrime.gov.in",
    "gov.in",
    "nic.in",
)

RISKY_TLDS: tuple[str, ...] = (
    ".xyz",
    ".top",
    ".click",
    ".info",
    ".site",
    ".online",
    ".club",
    ".shop",
    ".link",
    ".vip",
    ".icu",
    ".buzz",
    ".cc",
    ".tk",
)

SHORTENERS: tuple[str, ...] = (
    "bit.ly",
    "tinyurl.com",
    "rb.gy",
    "cutt.ly",
    "is.gd",
    "shorturl.at",
    "t.co",
    "ow.ly",
)

URGENCY_PATTERNS: list[tuple[str, int, str, str]] = [
    (r"digital\s+arrest|cbi\s+officer|ncb|ed\s+summon|supreme\s+court\s+order|skype\s+verification", 45, "digital_arrest", "Digital Arrest coercion keywords detected — law enforcement never interrogates via video call."),
    (r"electricity|bescom|msedcl|tata\s+power|power\s+will\s+be\s+cut|bill\s+not\s+updated", 34, "electricity", "Fake electricity disconnection scare pattern detected."),
    (r"kyc\s+(expir|suspend|block|updat|verif)|pan\s+(block|link)|account\s+(suspend|block|frozen)", 30, "kyc", "Account/KYC suspension lure detected — banks never demand KYC via random SMS links."),
    (r"customs|fedex|dhl|illegal\s+parcel|narcotics|drugs\s+in\s+parcel", 36, "courier", "Fake courier/customs parcel threat detected."),
    (r"ipo\s+allot|guaranteed\s+return|whatsapp\s+stock|institutional\s+trading|double\s+money", 34, "ipo", "Fake IPO / high-return investment group lure detected."),
    (r"anydesk|teamviewer|quicksupport|rustdesk|apk\s+install|download\s+app", 42, "remote_access", "Remote-access app or sideloaded APK request detected — scammers use these to hijack OTPs/screens."),
    (r"within\s+\d+\s*(min|hour|hr)|tonight|immediately|urgent|last\s+warning|final\s+notice", 18, "urgency", "High-pressure urgency coercion language found."),
    (r"enter\s+(upi\s+)?pin\s+to\s+receive|collect\s+request|scan\s+qr\s+to\s+receive|refund\s+claim", 38, "qr", "Reverse-payment QR/UPI trap detected — entering a UPI PIN always sends money, never receives it."),
    (r"share\s+otp|forward\s+otp|cvv|verify\s+card\s+limit", 35, "phishing", "Explicit request for sensitive banking credentials/OTP detected."),
    (r"part[\s-]?time\s+job|like\s+youtube|telegram\s+task|daily\s+earning", 26, "job", "Part-time task / Telegram job scam pattern detected."),
]

SUSPICIOUS_UPI_KEYWORDS: tuple[str, ...] = (
    "kyc",
    "refund",
    "helpline",
    "support",
    "customs",
    "electricity",
    "care",
    "rbi",
    "npci",
    "prize",
    "lottery",
    "cashback",
    "claim",
    "cbi",
    "police",
    "verify",
    "official",
)


@dataclass
class LLMResult:
    score_delta: int
    extra_reason: str | None = None
    category: str | None = None


class LLMAnalyzerHook(Protocol):
    async def enrich(self, input_type: str, value: str, current_score: int) -> LLMResult | None:
        ...


class DefaultNoOpLLMHook:
    """Placeholder hook allowing an LLM API key to enrich scores without code changes."""

    async def enrich(self, input_type: str, value: str, current_score: int) -> LLMResult | None:
        settings = get_settings()
        if not settings.llm_api_key:
            return None
        # Integration point: call settings.llm_provider using settings.llm_api_key.
        return None


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _normalize_homoglyphs(text: str) -> str:
    replacements = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "@": "a", "!": "i"})
    return text.lower().translate(replacements)


def mask_input_value(input_type: str, value: str) -> str:
    v = value.strip()
    if input_type == "sms":
        return (v[:72] + "...") if len(v) > 75 else v
    if input_type == "phone" and len(v) >= 6:
        return f"{v[:3]}****{v[-3:]}"
    return v[:240]


@dataclass
class ClassificationResult:
    trust_score: int
    risk_level: str
    verdict: str
    category: str
    reasons: list[str]
    recommendations: list[str]
    report_count_match: int
    llm_enriched: bool = False


def _extract_urls(text: str) -> list[str]:
    pattern = re.compile(r"(https?://[^\s<>\"']+|www\.[^\s<>\"']+)", re.IGNORECASE)
    return pattern.findall(text)


def _analyze_url_risk(url: str) -> tuple[int, list[str], str | None]:
    score_penalty = 0
    reasons: list[str] = []
    category: str | None = None

    normalized_url = url if "://" in url else f"https://{url}"
    parsed = urlparse(normalized_url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return 0, [], None

    if parsed.scheme == "http":
        score_penalty += 12
        reasons.append(f"Unencrypted HTTP link detected ({host}) — real banks require HTTPS.")

    if any(host == s or host.endswith(f".{s}") for s in OFFICIAL_SUFFIXES):
        return 0, [f"Domain {host} matches an official verified banking/government suffix."], None

    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        score_penalty += 40
        reasons.append(f"Raw IP address used instead of a domain name ({host}).")
        category = "phishing"

    if host.startswith("xn--") or "xn--" in host:
        score_penalty += 38
        reasons.append(f"Punycode/homograph domain encoding detected ({host}).")
        category = "phishing"

    if any(host == s or host.endswith(f".{s}") for s in SHORTENERS):
        score_penalty += 22
        reasons.append(f"Shortened URL ({host}) hides the true destination website.")

    if any(host.endswith(tld) for tld in RISKY_TLDS):
        score_penalty += 26
        reasons.append(f"High-risk throwaway domain extension detected ({host}).")
        category = category or "kyc"

    domain_root = host.split(".")[0].replace("-", "")
    norm_root = _normalize_homoglyphs(domain_root)
    full_norm = _normalize_homoglyphs(host.replace("-", ""))

    for brand in PROTECTED_BRANDS:
        if brand in full_norm:
            score_penalty += 38
            reasons.append(
                f"Lookalike banking domain detected: '{host}' imitates '{brand}' outside its official website."
            )
            category = category or "kyc"
            break
        dist = _levenshtein(norm_root, brand)
        if 0 < dist <= 2 and len(norm_root) >= 4:
            score_penalty += 36
            reasons.append(
                f"Typosquatted domain '{host}' closely resembles official brand '{brand}'."
            )
            category = category or "kyc"
            break

    if re.search(r"kyc|verify|update|login|secure|refund|reward", parsed.path + host, re.I):
        score_penalty += 14
        reasons.append("URL contains credential-harvesting keywords (KYC/verify/login/refund).")

    return score_penalty, reasons, category


def _analyze_upi(value: str) -> tuple[int, list[str], str | None]:
    score_penalty = 0
    reasons: list[str] = []
    category: str | None = None

    raw = value.strip()
    pa = raw
    if raw.lower().startswith("upi://"):
        qs = parse_qs(urlparse(raw).query)
        pa = (qs.get("pa") or [""])[0]
        note = " ".join(qs.get("tn") or [])
        am = (qs.get("am") or [""])[0]
        if am:
            reasons.append(f"QR code pre-fills an outgoing debit amount of ₹{am}.")
            score_penalty += 15
        if re.search(r"receive|refund|cashback|reward|claim|kyc", note, re.I):
            score_penalty += 40
            reasons.append(
                "QR payment note claims you will 'receive/refund' money — scanning a UPI QR always debits you."
            )
            category = "qr"

    lowered = pa.lower()
    if "@" not in lowered:
        if re.fullmatch(r"\+?\d[\d\s-]{8,14}", raw):
            return _analyze_phone(raw)
        score_penalty += 12
        reasons.append("UPI ID format looks irregular (expected handle@bankpsp).")
        return score_penalty, reasons, category

    handle, psp = lowered.split("@", 1)
    for kw in SUSPICIOUS_UPI_KEYWORDS:
        if kw in handle:
            score_penalty += 32
            reasons.append(
                f"Suspicious impersonation keyword '{kw}' found in UPI handle ({pa})."
            )
            category = category or "kyc"
            break

    if re.search(r"\d{6,}", handle):
        score_penalty += 10
        reasons.append("UPI handle contains a long numeric sequence common in disposable mule IDs.")

    known_psps = ("okhdfcbank", "okaxis", "okicici", "oksbi", "ybl", "ibl", "axl", "paytm", "upi", "sbi", "hdfc")
    if not any(psp.startswith(k) for k in known_psps):
        score_penalty += 14
        reasons.append(f"Uncommon UPI PSP suffix '@{psp}' — verify payee name carefully.")

    return score_penalty, reasons, category


def _analyze_phone(value: str) -> tuple[int, list[str], str | None]:
    digits = re.sub(r"\D", "", value)
    score_penalty = 0
    reasons: list[str] = []
    if len(digits) >= 10 and (digits.startswith("92") or value.strip().startswith("+44") or value.strip().startswith("+1")):
        if not value.strip().startswith("+91"):
            score_penalty += 28
            reasons.append("International prefix used — Indian banks and TRAI/CBI do not call from foreign numbers.")
    if re.fullmatch(r"(91)?(1800\d{6,7}|140\d{7})", digits):
        reasons.append("Matches an Indian toll-free / promotional prefix; still confirm via Mutual Handshake.")
    if not reasons:
        reasons.append("No structural red flags in number format; verify caller via Mutual Bank Handshake.")
    return score_penalty, reasons, None


async def classify_scam(
    db: AsyncSession,
    input_type: str,
    value: str,
    llm_hook: LLMAnalyzerHook | None = None,
) -> ClassificationResult:
    """Evaluate UPI/phone/SMS/URL/QR input using DB intelligence + layered heuristics."""
    cleaned = value.strip()
    lowered = cleaned.lower()
    risk_points = 0
    reasons: list[str] = []
    category = "general"
    report_count_match = 0

    # 1. Cross-check Mule Intelligence & Community Scam Reports
    tokens = {lowered}
    if lowered.startswith("upi://"):
        qs = parse_qs(urlparse(cleaned).query)
        pa = (qs.get("pa") or [""])[0].lower()
        if pa:
            tokens.add(pa)
    urls = _extract_urls(cleaned)
    for u in urls:
        parsed = urlparse(u if "://" in u else f"https://{u}")
        if parsed.hostname:
            tokens.add(parsed.hostname.lower())

    mule_stmt = select(MuleIntelligence).where(
        or_(*[func.lower(MuleIntelligence.upi_id) == t for t in tokens])
    )
    mule_row = (await db.execute(mule_stmt)).scalar_one_or_none()
    if mule_row is not None:
        risk_points += max(55, mule_row.risk_score - 15)
        report_count_match += mule_row.report_count
        category = mule_row.category
        reasons.append(
            f"Flagged by {mule_row.reporting_banks_count} banks as a suspected mule account ({mule_row.report_count} reports, status: {mule_row.status})."
        )

    like_clauses = [func.lower(ScamReport.scammer_identifier).contains(t) for t in tokens if len(t) >= 5]
    if not like_clauses and len(lowered) >= 5:
        like_clauses.append(func.lower(ScamReport.scammer_identifier).contains(lowered))

    if like_clauses:
        report_rows = (await db.execute(select(ScamReport).where(or_(*like_clauses)))).scalars().all()
        if report_rows:
            total_reports = sum(r.report_count for r in report_rows)
            report_count_match += total_reports
            first = report_rows[0]
            category = first.category
            risk_points += min(65, 32 + total_reports * 3)
            reasons.append(
                f"Reported {total_reports} times in CanaryVault India Radar for {first.category.replace('_', ' ')} scams."
            )

    # 2. Input-specific analyzers
    if input_type in ("upi", "qr"):
        p, rs, cat = _analyze_upi(cleaned)
        risk_points += p
        reasons.extend(rs)
        if cat:
            category = cat
    elif input_type == "phone":
        p, rs, cat = _analyze_phone(cleaned)
        risk_points += p
        reasons.extend(rs)
        if cat:
            category = cat
    elif input_type == "url":
        p, rs, cat = _analyze_url_risk(cleaned)
        risk_points += p
        reasons.extend(rs)
        if cat:
            category = cat
    elif input_type == "sms":
        for pattern, weight, cat, msg in URGENCY_PATTERNS:
            if re.search(pattern, lowered, re.IGNORECASE):
                risk_points += weight
                reasons.append(msg)
                if category == "general":
                    category = cat
        for u in urls:
            p, rs, cat = _analyze_url_risk(u)
            risk_points += p
            reasons.extend(rs)
            if cat and category == "general":
                category = cat
        # Check for phone numbers inside SMS that match reports
        phone_matches = re.findall(r"(?:\+91[\s-]?)?[6-9]\d{9}", cleaned)
        if phone_matches:
            ph_rows = (
                await db.execute(
                    select(ScamReport).where(
                        or_(*[ScamReport.scammer_identifier.contains(ph[-10:]) for ph in phone_matches])
                    )
                )
            ).scalars().all()
            if ph_rows:
                cnt = sum(r.report_count for r in ph_rows)
                report_count_match += cnt
                risk_points += 40
                reasons.append(f"Embedded phone number matches {cnt} community scam reports.")

    # Optional future LLM enrichment hook
    llm_enriched = False
    hook = llm_hook or DefaultNoOpLLMHook()
    llm_out = await hook.enrich(input_type, cleaned, max(0, 100 - risk_points))
    if llm_out is not None:
        llm_enriched = True
        risk_points += llm_out.score_delta
        if llm_out.extra_reason:
            reasons.append(llm_out.extra_reason)
        if llm_out.category:
            category = llm_out.category

    trust_score = max(0, min(100, 96 - risk_points))

    if trust_score >= 75:
        risk_level = "green"
        verdict = "Low Risk — No strong scam signals found"
        if not reasons:
            reasons.append("Clean format with zero matches in community reports or bank mule feeds.")
        recommendations = [
            "Still double-check the verified banking payee name before sending money.",
            "Remember: you never need to enter a UPI PIN to receive funds.",
        ]
    elif trust_score >= 45:
        risk_level = "yellow"
        verdict = "Caution — Verify before taking action"
        recommendations = [
            "Do not click links or transfer money until confirmed via an official bank app or helpline.",
            "If this came from a caller claiming to be your bank, trigger a Mutual Bank Handshake.",
        ]
    else:
        risk_level = "red"
        verdict = "High Risk — Likely Scam or Fraud Attempt"
        recommendations = [
            "Stop immediately: do not pay, scan QR codes, share OTPs, or install remote-access apps.",
            "If no money was lost, report on Sanchar Saathi Chakshu. If money was debited, call 1930 immediately.",
            "Use CanaryVault Report Builder to compile a 1930 / cybercrime.gov.in evidence pack.",
        ]

    # Deduplicate reasons while preserving order
    unique_reasons = list(dict.fromkeys(reasons))

    return ClassificationResult(
        trust_score=trust_score,
        risk_level=risk_level,
        verdict=verdict,
        category=category,
        reasons=unique_reasons,
        recommendations=recommendations,
        report_count_match=report_count_match,
        llm_enriched=llm_enriched,
    )
