import asyncio
import logging
import re

import httpx

from app.tools.sources import clean_html_description

logger = logging.getLogger(__name__)

GREENHOUSE_BASE = "https://boards-api.greenhouse.io/v1/boards"

GREENHOUSE_COMPANIES = [
    "stripe", "shopify", "notion", "figma", "cloudflare",
    "robinhood", "doordash", "coinbase", "couchbase", "coda",
    "zapier", "webflow", "canva", "atlassian", "hubspot",
    "plaid", "hashicorp", "circleci", "launchdarkly", "twilio",
]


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


async def _fetch_company_jobs(client: httpx.AsyncClient, company: str) -> list[dict]:
    url = f"{GREENHOUSE_BASE}/{company}/jobs"
    params = {"content": "true"}
    try:
        resp = await client.get(url, params=params)
        if resp.status_code != 200:
            return []
        data = resp.json()
        return data.get("jobs", [])
    except Exception:
        return []


async def search_greenhouse(
    role: str,
    location: str = "argentina",
    max_results: int = 15,
    max_companies: int = 10,
) -> list[dict]:
    jobs = []
    role_keywords = role.split()
    target_companies = GREENHOUSE_COMPANIES[:max_companies]

    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            tasks = [_fetch_company_jobs(client, c) for c in target_companies]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        for company, company_jobs in zip(target_companies, results):
            if isinstance(company_jobs, Exception):
                continue
            for j in company_jobs:
                title = j.get("title", "")
                if not _matches_role(title, role_keywords):
                    continue

                loc = ""
                offices = j.get("offices", []) or []
                if offices:
                    loc = offices[0].get("name", "")
                departments = j.get("departments", []) or []
                dept = departments[0].get("name", "") if departments else ""

                desc = clean_html_description(j.get("content", "") or "")

                jobs.append({
                    "title": title,
                    "company": company.title(),
                    "location": loc,
                    "source": "Greenhouse",
                    "salary_range": None,
                    "requirements": [],
                    "posting_date": j.get("updated_at", ""),
                    "url": j.get("absolute_url", ""),
                    "seniority": _infer_seniority(title),
                    "modality": _infer_remote(loc, desc),
                    "description": desc,
                })
    except Exception as e:
        logger.warning(f"Greenhouse search error: {e}")

    return jobs[:max_results]
