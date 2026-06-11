import asyncio
import logging
import re

import httpx

from app.tools.sources import clean_html_description

logger = logging.getLogger(__name__)

LEVER_BASE = "https://api.lever.co/v0/postings"

LEVER_COMPANIES = [
    "affirm", "airtable", "algolia", "asana", "auth0",
    "benchling", "betterup", "braze", "brex",
    "calendly", "carta", "cloudflare", "confluent",
    "datadog", "databricks", "doordash", "dropbox",
    "duolingo", "eventbrite", "flexport",
    "gusto", "hubspot", "huggingface", "instacart", "intercom",
    "lattice", "miro", "monday", "nuro",
    "opendoor", "pagerduty", "paloalto", "patreon",
    "plaid", "pluralsight", "reddit", "robinhood",
    "samsara", "sentinelone", "snowflake", "splunk",
    "stripe", "sumologic", "superhuman", "twilio",
    "uber", "unity", "upwork", "wayfair",
    "yelp", "zenefits", "zoom",
]

_dead_slugs: set[str] = set()


def _infer_seniority(title: str) -> str:
    t = title.lower()
    if any(w in t for w in ["senior", "sr", "lead", "staff", "principal"]):
        return "Senior"
    if any(w in t for w in ["junior", "jr", "entry", "intern", "trainee"]):
        return "Junior"
    if any(w in t for w in ["mid", "semi-senior", "semi senior", "ssr"]):
        return "Semi-Senior"
    return "Not specified"


def _infer_remote(location: str, desc: str) -> str:
    combined = (location + " " + desc).lower()
    if "remote" in combined or "remoto" in combined:
        return "Remoto"
    if "hybrid" in combined or "hibrido" in combined:
        return "Hibrido"
    return "Presencial"


def _matches_role(title: str, role_keywords: list[str]) -> bool:
    if not role_keywords:
        return True
    title_lower = title.lower()
    return any(k.lower() in title_lower for k in role_keywords)


async def _fetch_lever_jobs(client: httpx.AsyncClient, slug: str) -> list[dict]:
    if slug in _dead_slugs:
        return []
    url = f"{LEVER_BASE}/{slug}"
    params = {"mode": "json"}
    try:
        resp = await client.get(url, params=params)
        if resp.status_code == 404:
            _dead_slugs.add(slug)
            return []
        if resp.status_code != 200:
            return []
        data = resp.json()
        if isinstance(data, list):
            return data
        return data.get("postings", data.get("data", []))
    except Exception:
        return []


async def search_lever(
    role: str,
    location: str = "argentina",
    max_results: int = 15,
    max_companies: int = 10,
) -> list[dict]:
    jobs = []
    role_keywords = role.split()
    target_companies = LEVER_COMPANIES[:max_companies]

    try:
        async with httpx.AsyncClient(timeout=6, follow_redirects=True) as client:
            tasks = [_fetch_lever_jobs(client, s) for s in target_companies]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        for slug, postings in zip(target_companies, results):
            if isinstance(postings, Exception) or not isinstance(postings, list):
                continue
            for p in postings:
                text = p.get("text", "") or p.get("title", "")
                if not _matches_role(text, role_keywords):
                    continue

                categories = p.get("categories", {}) or {}
                loc = categories.get("location", "") or p.get("country", "")
                commitment = categories.get("commitment", "") or ""

                desc = clean_html_description(p.get("description", "") or p.get("descriptionPlain", "") or "")

                salary_range = p.get("salaryRange", {}) or {}
                salary = None
                if salary_range.get("min") and salary_range.get("max"):
                    salary = f"{salary_range['min']}-{salary_range['max']} {salary_range.get('currency', '')}"

                hosted_url = p.get("hostedUrl", "") or p.get("applyUrl", "")

                jobs.append({
                    "title": text,
                    "company": slug.title(),
                    "location": loc,
                    "source": "Lever",
                    "salary_range": salary,
                    "requirements": [],
                    "posting_date": p.get("createdAt", ""),
                    "url": hosted_url,
                    "seniority": _infer_seniority(text),
                    "modality": _infer_remote(loc, desc),
                    "description": desc,
                })
    except Exception as e:
        logger.warning(f"Lever search error: {e}")

    return jobs[:max_results]
