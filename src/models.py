from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


LLMMode = Literal["none", "gemini"]


@dataclass
class Lead:
    id: str
    name: str
    email: str
    company: str = ""
    website: str = ""
    role: str = ""
    source: str = ""
    message: str = ""


@dataclass
class Enrichment:
    email_domain: str
    is_personal_email: bool
    website_text: str = ""


@dataclass
class Analysis:
    intent: Literal["hire_agency", "partnership", "support", "job_seeker", "spam", "unclear"]
    seniority: Literal["founder", "vp", "director", "manager", "ic", "unknown"]
    budget_signal: Literal["explicit", "implicit", "none"]
    timeline_signal: Literal["urgent", "this_quarter", "this_year", "none"]
    industry_guess: str
    evidence: list[str] = field(default_factory=list)
    rationale: str = ""
    flags: dict[str, bool] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Score:
    total: int
    label: Literal["Hot", "Warm", "Cold"]
    breakdown: dict[str, int]
    confidence: float
    needs_review: bool


@dataclass
class QualificationResult:
    lead: Lead
    enrichment: Enrichment
    analysis: Analysis
    score: Score
    actions: list[str]

