# Intern 011 — Submission (Lead Qualification Agent)

## Part 1: Pick Your Domain

**Area**: Engineering/automation (agentic systems that remove repetitive work). I want to learn more in the field and gain experience to eventually start something of my own.

**Why Single Grain**: Single Grain is already automating many things while constantly gathering new clients/lead which is exactly the kind of environment where small, scrappy automations quickly turn into a real product advantage.

**Most impressive thing I’ve shipped**: 

- Project: Gateway Dashboard and analytics for Velavu
- Proof: [https://github.com/mithustar39/Sleep-Tracker-Hack-the-Hill---Mithun-Surya-Henry-Ryan/tree/main](https://github.com/mithustar39/Sleep-Tracker-Hack-the-Hill---Mithun-Surya-Henry-Ryan/tree/main)
  - Optimizes sleep plan for people suffering from insomnia, and the cool thing is, that is completely personalized (everyone's system works differently). The device is an embedded system, using a heart rate sensor to tracks a user's sleep throughout long periods (months), using this data to train a machine learning model. This ML model then tells the website/application what recommendations to give the user, and offer a personalized and detailed sleep plan for the user. The suggestions and plan will become increasingly more accurate, allowing the user to be confident that they are maximizing their sleep potential.
- What I Shipped: Reinforcement Learning Algorithm and Integrating AI for website

---

## Part 2: Agentify a Manual Workflow

### Step 1: Workflow picked — **Option B (Lead Qualification)**

**Manual process:**

- When a new lead fills out the contact form, someone manually looks up the company, checks their website, estimates revenue, reviews their LinkedIn, and decides whether they're worth a sales call. Takes 10-15 minutes per lead. We get 30-50 leads per week.
- They route it to: sales now vs. later nurture vs. ignore (spam/job seekers).

**Goal of the agent**: Cut the 10–15 minutes of per-lead triage into an automated first pass that is:

- fast (seconds),
- consistent (deterministic scoring),
- and safe (flags uncertain cases for human review).

---

### Step 2: Agent design

#### What the agent does (step-by-step)

1. **Takes in** a batch of leads from JSON or CSV (name/email/company/role/source/message).
2. **Clean** leads to reduce repeated work (best-effort).
3. **Enrich (lightweight)**:
  - Identify personal vs. work email domain.
  - Optionally fetch homepage text (best-effort) when `--fetch-website` is enabled.
4. **Extract / analyze**:
  - Default mode: offline heuristics(no AI model) extract intent/seniority/budget/timeline signals.
  - Optional mode: Gemini produces a structured JSON analysis (intent, evidence, rationale).
  - If Gemini errors or returns invalid JSON: **fallback** to heuristics and mark `needs_review=true`.
5. **Score deterministically** from extracted signals (so the decision logic is stable and debuggable).
6. **Label + route**: classify Hot/Warm/Cold and suggest next actions.
7. **Write outputs**:
  - One Markdown per lead.
  - A batch `digest.md` grouped by label.

#### What the output means (the “decision card” schema)

Each lead produces a Markdown “Decision Card” plus a row in the console digest:

- **intent**: one of `hire_agency`, `partnership`, `support`, `job_seeker`, `spam`, `unclear`
- **score.total**: deterministic numeric score from a point breakdown (intent + seniority + budget + timeline + email domain + industry fit)
- **score.label**:
  - `Hot` if score \ge 8
  - `Warm` if score is 3..7
  - `Cold` otherwise
- **score.confidence**: heuristic confidence 0.05..0.95 that decreases with missing company and personal email domains
- **score.needs_review**: whether a human should sanity-check before routing (set when intent is unclear or confidence is low)
- **evidence**: short bullet list of which signals triggered (designed to be auditable)
- **rationale**: brief narrative explanation (for fast human scanning)
- **actions**: suggested routing actions (simulated in this prototype)

#### Architecture (tools, models, data sources)

**Runtime**: Python 3.11+

**Inputs**

- JSON/CSV lead exports (e.g., from a form tool, CRM export, webhook collector).

**Enrichment**

- Optional homepage fetch using `requests` + `beautifulsoup4` (best effort).

**Models**

- Default (no API keys): deterministic heuristics.
- Optional LLM: Gemini `gemini-1.5-flash` for structured extraction only.

**Outputs**

- Markdown files written to `outputs/`:
  - `outputs/<lead_id>.md` decision cards
  - `outputs/digest.md` summary

**How it connects**

- Single command runs an end-to-end pipeline:
  - `python -m src.main qualify <leads.json> --llm none`
  - or `--llm gemini` for nicer extraction with fallback.

#### What stays human (and why)

- **Review anything flagged `needs_review=true`**:
  - ambiguous intent,
  - missing company,
  - personal email reduces confidence,
  - or LLM failure fallback.
  This prevents automation from confidently routing bad data to sales.
- **Tune scoring weights / thresholds**:
  - As real outcomes are observed (qualified → meeting booked → closed), humans should adjust scoring thresholds and point allocations.

#### Edge cases (what can go wrong + handling)

- **Spam and job-seekers**:
  - Heuristics detect common spam/job-seeker language and route away from sales.
- **Missing company / vague message**:
  - Mark `needs_review=true` and lower confidence; still produce an output card so nothing gets dropped.
- **Website fetch failures (timeouts, blocked sites, empty pages)**:
  - Website enrichment is best-effort; failure doesn’t break the run.
- **LLM failures (rate limits, invalid JSON, outages)**:
  - Gemini mode is optional and guarded; failures fall back to heuristics and record `flags.llm_failed=true` (without forcing human review).
- **Personal email domains**:
  - Penalize confidence/score lightly to reduce false positives.

---

### Step 3: Working prototype

Repo: 

Demo: [https://youtu.be/LumPqftaszc](https://youtu.be/LumPqftaszc)

#### How to run (no API keys required)

```bash
pip install -r requirements.txt
python -m src.main qualify leads/sample_leads.json --llm none
```

You’ll get:

- Console summary table (id/label/score/confidence/review/intent/company)
- Markdown outputs in `outputs/`

#### Optional: run with Gemini extraction (free tier)

```powershell
$env:GEMINI_API_KEY="YOUR_KEY"
python -m src.main qualify leads/sample_leads.json --llm gemini
```

If Gemini fails, the run still completes and falls back to heuristics; the output card records `flags.llm_failed=true`.

---

## Part 3: The Meta Question (3–5 sentences)

The most tedious thing I’ve done recently is repeatedly triaging inbound requests (messages that mix real prospects with spam, support, and job seekers) and deciding what deserves synchronous human time. I’d agentify it by standardizing the intake format, running a deterministic first-pass classifier with confidence scoring, and only escalating uncertain cases to a human queue. The key is to make the routing logic transparent and measurable so it can be tuned based on outcomes. Over time, the human queue becomes a training/tuning signal rather than ongoing busywork.