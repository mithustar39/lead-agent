from __future__ import annotations

import json
import os
from typing import Any

from .models import Analysis, Enrichment, Lead


def _to_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        s = v.strip().lower()
        if s in {"true", "t", "yes", "y", "1"}:
            return True
        if s in {"false", "f", "no", "n", "0", ""}:
            return False
    return bool(v)


def _coerce_analysis(obj: dict[str, Any]) -> Analysis:
    # Minimal coercion/guardrails; scoring remains deterministic.
    intent = obj.get("intent") or "unclear"
    seniority = obj.get("seniority") or "unknown"
    budget_signal = obj.get("budget_signal") or "none"
    timeline_signal = obj.get("timeline_signal") or "none"
    industry_guess = obj.get("industry_guess") or "unknown"
    evidence = obj.get("evidence") or []
    rationale = obj.get("rationale") or ""
    flags = obj.get("flags") or {}
    if not isinstance(evidence, list):
        evidence = []
    if not isinstance(flags, dict):
        flags = {}

    return Analysis(
        intent=intent,
        seniority=seniority,
        budget_signal=budget_signal,
        timeline_signal=timeline_signal,
        industry_guess=str(industry_guess)[:60],
        evidence=[str(x)[:140] for x in evidence][:10],
        rationale=str(rationale)[:900],
        flags={str(k): _to_bool(v) for k, v in flags.items()},
        raw=obj,
    )


def analyze_with_gemini(lead: Lead, enrichment: Enrichment) -> Analysis:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    # Lazy import so heuristics-only mode doesn't require Gemini deps at runtime.
    import google.generativeai as genai  # type: ignore

    genai.configure(api_key=api_key)

    model = genai.GenerativeModel("gemini-1.5-flash")

    schema = {
        "intent": "hire_agency|partnership|support|job_seeker|spam|unclear",
        "seniority": "founder|vp|director|manager|ic|unknown",
        "budget_signal": "explicit|implicit|none",
        "timeline_signal": "urgent|this_quarter|this_year|none",
        "industry_guess": "string (short)",
        "evidence": ["string", "string"],
        "rationale": "2-4 sentences",
        "flags": {"personal_email": True, "missing_company": False, "needs_review": False},
    }

    prompt = f"""
You are qualifying an inbound marketing lead for a digital marketing agency.

Return ONLY valid JSON (no markdown, no code fences) that matches this schema:
{json.dumps(schema, indent=2)}

Rules:
- evidence must quote/point to specific phrases from the lead message (and optionally website text).
- If spam or job-seeker, set intent accordingly and set flags.needs_review=false.
- If anything is ambiguous, set flags.needs_review=true and use intent="unclear" when appropriate.

Lead:
name={lead.name}
email={lead.email}
company={lead.company}
role={lead.role}
website={lead.website}
source={lead.source}
message={lead.message}

Website_text_excerpt:
{(enrichment.website_text or '')[:2500]}
""".strip()

    resp = model.generate_content(prompt)
    text = (resp.text or "").strip()
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError("Gemini response was not a JSON object.")
    return _coerce_analysis(obj)

