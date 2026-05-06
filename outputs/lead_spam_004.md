# Lead Decision Card — lead_spam_004

- **Name**: K
- **Email**: k@k.co
- **Company**: K
- **Role**: (unknown)
- **Source**: contact_form

## Decision
- **Label**: **Cold**
- **Score**: -7
- **Confidence**: 0.9
- **Needs human review**: False

## Breakdown
- **intent**: -10
- **seniority**: 0
- **budget**: 3
- **timeline**: 0
- **personal_email**: 0
- **industry_fit**: 0

## Analysis
- **Intent**: spam
- **Seniority**: unknown
- **Budget signal**: explicit
- **Timeline signal**: none
- **Industry guess**: unknown

### Evidence
- Spam-like offer keywords detected
- Budget mention detected
- Gemini failed; fell back to heuristics

### Rationale
Message contains spam-like keywords/links. There is at least a weak budget/pricing signal.

## Actions (simulated)
- Do not route to sales
- Send redirect/auto-response
- Tag: non-sales

## Raw message

```
Best SEO service!!! 1000 backlinks for $9.99. Click here: http://bit.ly/xyz
```
