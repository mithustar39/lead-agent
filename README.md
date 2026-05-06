# Intern 011 — Lead Qualification Agent (free-tier)

A **working prototype** of an agent that qualifies inbound leads as **Hot / Warm / Cold**, with **heuristics-first** scoring and an **optional Gemini mode** for nicer extraction/rationales.

## Submission write-up

See `SUBMISSION.md` (Parts 1–3 of the challenge).

## What it does

- Reads leads from JSON or CSV
- Enriches lightly (email domain + optional website homepage text)
- Extracts intent signals
  - Default: offline heuristics (always works)
  - Optional: Gemini (`--llm gemini`) with automatic fallback to heuristics
- Scores deterministically + outputs a decision card per lead and a batch digest

## Output fields (console)

After a run, the CLI prints a one-line summary per lead:

- **id**: Lead identifier from the input file (used as the output filename).
- **label**: Final classification based on the numeric score.
  - `Hot`: score \(\ge 8\)
  - `Warm`: score \(3..7\)
  - `Cold`: score \(\le 2\)
- **score**: Deterministic total (sum of point breakdown in `src/heuristics.py`).
- **conf**: Confidence heuristic \(0.05..0.95\) based on missing company / personal email / “non-sales” certainty.
- **review**: Whether a human should review before routing. True if extraction was ambiguous or confidence is low.
- **intent**: Extracted lead intent:
  - `hire_agency`, `partnership`, `support`, `job_seeker`, `spam`, `unclear`
- **company**: Company string from the input (may be blank).

## How it works (end-to-end)

1) **Load + dedupe** leads from the input file.

2) **Enrich (lightweight)**:
- Parses the email domain and marks common personal domains (gmail/yahoo/etc).
- Optional `--fetch-website` attempts to fetch and extract homepage text.

3) **Analyze / extract signals**:
- `--llm none`: uses offline heuristics only.
- `--llm gemini`: asks Gemini to return a strict JSON object (intent/seniority/budget/timeline/evidence/rationale).
  - If Gemini fails or returns invalid JSON, the run falls back to heuristics and records `flags.llm_failed=true` in the per-lead output card.

4) **Score + label**:
- Converts extracted signals into a point breakdown and total score.
- Assigns `Hot/Warm/Cold` label from the score.

5) **Write outputs**:
- `outputs/<lead_id>.md`: “Lead Decision Card” with evidence, rationale, score breakdown, and suggested actions.
- `outputs/digest.md`: batch summary grouped by `Hot/Warm/Cold`.

## Quickstart

1) Install Python 3.11+

2) Install deps

```bash
pip install -r requirements.txt
```

3) Run the demo (no keys required)

```bash
python -m src.main qualify leads/sample_leads.json --llm none
```

Outputs are written to `outputs/`.

## Optional: enable Gemini mode (free tier)

1) Create a Gemini API key in Google AI Studio.

2) Set an environment variable:

- PowerShell:

```powershell
$env:GEMINI_API_KEY="YOUR_KEY"
```

3) Run with Gemini:

```bash
python -m src.main qualify leads/sample_leads.json --llm gemini
```

If Gemini rate-limits/errors/returns invalid JSON, the run **auto-falls back** to heuristics. It records `flags.llm_failed=true` in the output card; `needs_review` is still determined by the heuristics + confidence.

## CLI

```bash
python -m src.main qualify <path_to_json_or_csv> [--llm none|gemini] [--fetch-website] [--out outputs]
```

## Files

- `src/main.py`: CLI entrypoint
- `src/pipeline.py`: end-to-end qualify pipeline
- `src/heuristics.py`: extraction + scoring helpers
- `src/gemini_analyzer.py`: optional Gemini JSON extraction
- `src/report.py`: Markdown outputs
- `leads/sample_leads.json`: sample inputs

