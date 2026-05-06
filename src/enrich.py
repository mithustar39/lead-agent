from __future__ import annotations

import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from .models import Enrichment, Lead


PERSONAL_EMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "icloud.com",
    "proton.me",
    "protonmail.com",
}


def _email_domain(email: str) -> str:
    if "@" not in email:
        return ""
    return email.split("@", 1)[1].lower().strip()


def _normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if not re.match(r"^https?://", url, flags=re.I):
        url = "https://" + url
    parsed = urlparse(url)
    if not parsed.netloc:
        return ""
    return parsed.geturl()


def fetch_homepage_text(url: str, timeout_s: int = 10) -> str:
    url = _normalize_url(url)
    if not url:
        return ""
    try:
        resp = requests.get(
            url,
            timeout=timeout_s,
            headers={
                "User-Agent": "intern011-lead-agent/0.1 (prototype)",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if resp.status_code >= 400:
            return ""
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.extract()
        text = " ".join(soup.get_text(" ").split())
        return text[:8000]
    except Exception:
        return ""


def enrich_lead(lead: Lead, fetch_website: bool) -> Enrichment:
    domain = _email_domain(lead.email)
    website_text = fetch_homepage_text(lead.website) if fetch_website else ""
    return Enrichment(
        email_domain=domain,
        is_personal_email=(domain in PERSONAL_EMAIL_DOMAINS),
        website_text=website_text,
    )

