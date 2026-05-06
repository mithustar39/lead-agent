from __future__ import annotations

import re

from .models import Analysis, Enrichment, Lead, Score


_BUDGET_RE = re.compile(
    r"(\$|usd)\s*([0-9]{1,3}(?:[,\.][0-9]{3})*|[0-9]+)\s*(k|/mo|per\s*month|monthly|month)?",
    flags=re.I,
)
_BUDGET_RANGE_RE = re.compile(r"\$\s*\d+.*(-|to|–).*\$\s*\d+", flags=re.I)


def _contains_any(text: str, words: list[str]) -> bool:
    t = text.lower()
    return any(w in t for w in words)


def heuristic_analyze(lead: Lead, enrichment: Enrichment) -> Analysis:
    msg = (lead.message or "").strip()
    role = (lead.role or "").strip()
    combined = f"{msg}\n{role}\n{lead.company}\n{enrichment.website_text}"
    evidence: list[str] = []
    flags = {
        "personal_email": enrichment.is_personal_email,
        "missing_company": not bool((lead.company or "").strip()),
        "needs_review": False,
    }

    # Intent
    if _contains_any(combined, ["intern", "resume", "cv", "job", "hiring manager"]):
        intent = "job_seeker"
        evidence.append("Job-seeker language detected")
    elif _contains_any(combined, ["backlinks", "seo service", "guest post", "1000 backlinks", "casino", "loan"]):
        intent = "spam"
        evidence.append("Spam-like offer keywords detected")
    elif _contains_any(combined, ["partnership", "affiliate", "integrate", "co-marketing"]):
        intent = "partnership"
        evidence.append("Partnership keywords detected")
    elif _contains_any(combined, ["support", "help me log", "bug", "error", "billing issue"]):
        intent = "support"
        evidence.append("Support keywords detected")
    elif _contains_any(
        combined,
        [
            "agency",
            "marketing",
            "seo",
            "paid",
            "ppc",
            "growth",
            "demand gen",
            "more leads",
            "lead gen",
            "leads from google",
            "pricing",
            "send pricing",
        ],
    ):
        intent = "hire_agency"
        evidence.append("Marketing services intent keywords detected")
    else:
        intent = "unclear"
        flags["needs_review"] = True

    # If clearly non-sales, don't require human review.
    if intent in {"spam", "job_seeker"}:
        flags["needs_review"] = False

    # Seniority
    r = (role or msg).lower()
    if _contains_any(r, ["founder", "cofounder", "co-founder", "ceo", "owner", "president"]):
        seniority = "founder"
        evidence.append("Founder/owner seniority detected")
    elif _contains_any(r, ["vp", "vice president", "cmo", "chief marketing", "head of marketing"]):
        seniority = "vp"
        evidence.append("VP+ seniority detected")
    elif _contains_any(r, ["director"]):
        seniority = "director"
        evidence.append("Director seniority detected")
    elif _contains_any(r, ["manager", "lead"]):
        seniority = "manager"
        evidence.append("Manager seniority detected")
    elif role.strip():
        seniority = "ic"
    else:
        seniority = "unknown"
        flags["needs_review"] = True

    # If clearly non-sales, ignore missing seniority/company review flags.
    if intent in {"spam", "job_seeker"}:
        flags["needs_review"] = False

    # Budget signal
    if _BUDGET_RANGE_RE.search(msg) or _BUDGET_RE.search(msg):
        budget_signal = "explicit"
        evidence.append("Budget mention detected")
    elif _contains_any(msg, ["budget", "pricing", "cost", "retainer"]):
        budget_signal = "implicit"
        evidence.append("Pricing/budget curiosity detected")
    else:
        budget_signal = "none"

    # Timeline signal
    if _contains_any(msg, ["asap", "urgent", "this week", "next week", "2-3 weeks"]):
        timeline_signal = "urgent"
        evidence.append("Urgent start language detected")
    elif _contains_any(msg, ["this quarter", "q1", "q2", "q3", "q4"]):
        timeline_signal = "this_quarter"
        evidence.append("Quarter timeline detected")
    elif _contains_any(msg, ["this year", "2026", "2027"]):
        timeline_signal = "this_year"
        evidence.append("Year timeline detected")
    else:
        timeline_signal = "none"

    # Industry guess (very rough)
    industry_guess = "unknown"
    if _contains_any(combined, ["saas", "b2b", "software"]):
        industry_guess = "B2B SaaS"
    elif _contains_any(combined, ["ecommerce", "shopify", "d2c"]):
        industry_guess = "Ecommerce"
    elif _contains_any(combined, ["local", "plumbing", "hvac", "home services"]):
        industry_guess = "Local services"

    rationale_bits = []
    if intent == "hire_agency":
        rationale_bits.append("Lead is looking for marketing help.")
    elif intent == "job_seeker":
        rationale_bits.append("Message appears to be a job/internship inquiry, not a sales lead.")
    elif intent == "spam":
        rationale_bits.append("Message contains spam-like keywords/links.")
    else:
        rationale_bits.append("Intent is unclear or non-standard.")
    if budget_signal != "none":
        rationale_bits.append("There is at least a weak budget/pricing signal.")
    if timeline_signal != "none":
        rationale_bits.append("There is a timeline/start signal.")
    if flags["personal_email"]:
        rationale_bits.append("Using a personal email domain reduces confidence.")
    if flags["missing_company"]:
        rationale_bits.append("Company is missing, which reduces confidence.")

    rationale = " ".join(rationale_bits)[:600]

    return Analysis(
        intent=intent,
        seniority=seniority,
        budget_signal=budget_signal,
        timeline_signal=timeline_signal,
        industry_guess=industry_guess,
        evidence=evidence[:8],
        rationale=rationale,
        flags=flags,
        raw={},
    )


def score_lead(lead: Lead, enrichment: Enrichment, analysis: Analysis) -> Score:
    breakdown: dict[str, int] = {}

    # Intent
    intent_points = {
        "hire_agency": 5,
        "partnership": 1,
        "support": -2,
        "job_seeker": -6,
        "spam": -10,
        "unclear": 0,
    }[analysis.intent]
    breakdown["intent"] = intent_points

    # Seniority
    seniority_points = {
        "founder": 3,
        "vp": 3,
        "director": 2,
        "manager": 1,
        "ic": 0,
        "unknown": 0,
    }[analysis.seniority]
    breakdown["seniority"] = seniority_points

    # Budget + timeline
    breakdown["budget"] = {"explicit": 3, "implicit": 1, "none": 0}[analysis.budget_signal]
    breakdown["timeline"] = {"urgent": 2, "this_quarter": 1, "this_year": 1, "none": 0}[analysis.timeline_signal]

    # Email domain quality
    breakdown["personal_email"] = -2 if enrichment.is_personal_email else 0

    # Light “fit” bonus if B2B SaaS-ish
    breakdown["industry_fit"] = 1 if analysis.industry_guess in {"B2B SaaS", "Ecommerce"} else 0

    total = sum(breakdown.values())

    if total >= 8:
        label = "Hot"
    elif total >= 3:
        label = "Warm"
    else:
        label = "Cold"

    # Confidence heuristic
    confidence = 0.75
    if analysis.intent in {"spam", "job_seeker"}:
        confidence = 0.9
    if analysis.flags.get("missing_company"):
        confidence -= 0.15
    if enrichment.is_personal_email:
        confidence -= 0.15
    confidence = max(0.05, min(0.95, confidence))

    needs_review = bool(analysis.flags.get("needs_review")) or confidence < 0.55

    return Score(
        total=total,
        label=label,
        breakdown=breakdown,
        confidence=round(confidence, 2),
        needs_review=needs_review,
    )


def route_actions(score: Score, analysis: Analysis) -> list[str]:
    if analysis.intent in {"spam", "job_seeker"}:
        return ["Do not route to sales", "Send redirect/auto-response", "Tag: non-sales"]
    if score.label == "Hot":
        return ["Send Slack alert to #hot-leads (simulated)", "Suggest booking link", "Create CRM record (simulated)"]
    if score.label == "Warm":
        return ["Add to daily sales digest", "Send short follow-up question email (suggested)"]
    return ["Tag: nurture", "Send polite 'not a fit' or 'need more info' response (suggested)"]

