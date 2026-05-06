from __future__ import annotations

import datetime as dt
import pathlib

from .models import QualificationResult


def _md_escape(s: str) -> str:
    return (s or "").replace("\r\n", "\n").strip()


def write_lead_card(out_dir: str, result: QualificationResult) -> pathlib.Path:
    p = pathlib.Path(out_dir)
    p.mkdir(parents=True, exist_ok=True)
    file_path = p / f"{result.lead.id}.md"

    lines: list[str] = []
    lines.append(f"# Lead Decision Card — {result.lead.id}")
    lines.append("")
    lines.append(f"- **Name**: {_md_escape(result.lead.name)}")
    lines.append(f"- **Email**: {_md_escape(result.lead.email)}")
    lines.append(f"- **Company**: {_md_escape(result.lead.company) or '(missing)'}")
    lines.append(f"- **Role**: {_md_escape(result.lead.role) or '(unknown)'}")
    lines.append(f"- **Source**: {_md_escape(result.lead.source) or '(unknown)'}")
    lines.append("")
    lines.append("## Decision")
    lines.append(f"- **Label**: **{result.score.label}**")
    lines.append(f"- **Score**: {result.score.total}")
    lines.append(f"- **Confidence**: {result.score.confidence}")
    lines.append(f"- **Needs human review**: {result.score.needs_review}")
    lines.append("")
    lines.append("## Breakdown")
    for k, v in result.score.breakdown.items():
        lines.append(f"- **{k}**: {v}")
    lines.append("")
    lines.append("## Analysis")
    lines.append(f"- **Intent**: {result.analysis.intent}")
    lines.append(f"- **Seniority**: {result.analysis.seniority}")
    lines.append(f"- **Budget signal**: {result.analysis.budget_signal}")
    lines.append(f"- **Timeline signal**: {result.analysis.timeline_signal}")
    lines.append(f"- **Industry guess**: {result.analysis.industry_guess}")
    lines.append("")
    lines.append("### Evidence")
    if result.analysis.evidence:
        for e in result.analysis.evidence:
            lines.append(f"- {e}")
    else:
        lines.append("- (none)")
    lines.append("")
    lines.append("### Rationale")
    lines.append(_md_escape(result.analysis.rationale) or "(none)")
    lines.append("")
    lines.append("## Actions (simulated)")
    for a in result.actions:
        lines.append(f"- {a}")
    lines.append("")
    lines.append("## Raw message")
    lines.append("")
    lines.append("```")
    lines.append(_md_escape(result.lead.message))
    lines.append("```")
    lines.append("")

    file_path.write_text("\n".join(lines), encoding="utf-8")
    return file_path


def write_digest(out_dir: str, results: list[QualificationResult]) -> pathlib.Path:
    p = pathlib.Path(out_dir)
    p.mkdir(parents=True, exist_ok=True)
    file_path = p / "digest.md"

    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines: list[str] = []
    lines.append(f"# Lead Qualification Digest ({now})")
    lines.append("")

    def section(label: str) -> None:
        items = [r for r in results if r.score.label == label]
        lines.append(f"## {label} ({len(items)})")
        lines.append("")
        for r in items:
            lines.append(
                f"- **{r.lead.id}** — {r.lead.company or '(missing)'} — score={r.score.total} "
                f"conf={r.score.confidence} review={r.score.needs_review} intent={r.analysis.intent}"
            )
        if not items:
            lines.append("- (none)")
        lines.append("")

    section("Hot")
    section("Warm")
    section("Cold")

    file_path.write_text("\n".join(lines), encoding="utf-8")
    return file_path

