from __future__ import annotations

from .enrich import enrich_lead
from .gemini_analyzer import analyze_with_gemini
from .heuristics import heuristic_analyze, route_actions, score_lead
from .models import LLMMode, QualificationResult


def qualify_one(*, lead, llm: LLMMode, fetch_website: bool) -> QualificationResult:
    enrichment = enrich_lead(lead, fetch_website=fetch_website)

    if llm == "gemini":
        try:
            analysis = analyze_with_gemini(lead, enrichment)
        except Exception:
            analysis = heuristic_analyze(lead, enrichment)
            # Don't automatically force human review just because the LLM failed.
            # The heuristics already set needs_review when intent/fields are ambiguous.
            analysis.flags["llm_failed"] = True
            analysis.evidence = (analysis.evidence or []) + ["Gemini failed; fell back to heuristics"]
    else:
        analysis = heuristic_analyze(lead, enrichment)

    score = score_lead(lead, enrichment, analysis)
    actions = route_actions(score, analysis)

    # Keep review flag consistent across analysis+score.
    if score.needs_review:
        analysis.flags["needs_review"] = True

    return QualificationResult(
        lead=lead,
        enrichment=enrichment,
        analysis=analysis,
        score=score,
        actions=actions,
    )

