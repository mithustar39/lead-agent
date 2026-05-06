from __future__ import annotations

import csv
import json
import pathlib
import re
from typing import Iterable

from .models import Lead


def _slugify(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_") or "lead"


def load_leads(path: str) -> list[Lead]:
    p = pathlib.Path(path)
    if not p.exists():
        raise FileNotFoundError(path)

    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON must be a list of lead objects.")
        leads: list[Lead] = []
        for idx, item in enumerate(data):
            if not isinstance(item, dict):
                raise ValueError(f"Lead at index {idx} must be an object.")
            lead_id = str(item.get("id") or f"{_slugify(item.get('company',''))}_{idx+1}")
            leads.append(
                Lead(
                    id=lead_id,
                    name=str(item.get("name") or ""),
                    email=str(item.get("email") or ""),
                    company=str(item.get("company") or ""),
                    website=str(item.get("website") or ""),
                    role=str(item.get("role") or ""),
                    source=str(item.get("source") or ""),
                    message=str(item.get("message") or ""),
                )
            )
        return leads

    if p.suffix.lower() == ".csv":
        with p.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            leads = []
            for idx, row in enumerate(reader):
                lead_id = str(row.get("id") or f"{_slugify(row.get('company',''))}_{idx+1}")
                leads.append(
                    Lead(
                        id=lead_id,
                        name=str(row.get("name") or ""),
                        email=str(row.get("email") or ""),
                        company=str(row.get("company") or ""),
                        website=str(row.get("website") or ""),
                        role=str(row.get("role") or ""),
                        source=str(row.get("source") or ""),
                        message=str(row.get("message") or ""),
                    )
                )
            return leads

    raise ValueError("Unsupported file type. Use .json or .csv")


def dedupe_leads(leads: Iterable[Lead]) -> list[Lead]:
    seen: set[tuple[str, str]] = set()
    out: list[Lead] = []
    for lead in leads:
        domain = (lead.email.split("@", 1)[1].lower().strip() if "@" in lead.email else "")
        key = (lead.email.lower().strip(), domain)
        if key in seen:
            continue
        seen.add(key)
        out.append(lead)
    return out

