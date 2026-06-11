import logging
import re
from typing import Optional

import httpx

from app.tools.sources import clean_html_description

logger = logging.getLogger(__name__)

REMOTIVE_BASE = "https://remotive.com/api/remote-jobs"

CATEGORY_MAP = {
    "QA Automation Engineer": "qa",
    "QA Engineer": "qa",
    "SDET": "qa",
    "QA Lead": "qa",
    "Python Developer": "software-development",
    "Full Stack Developer": "software-development",
    "Backend Developer": "software-development",
    "Frontend Developer": "software-development",
    "DevOps Engineer": "devops",
    "Data Engineer": "data",
    "AI Engineer": "artificial-intelligence",
    "Software Engineer": "software-development",
    "Data Scientist": "data",
    "Machine Learning Engineer": "artificial-intelligence",
    "Product Manager": "product",
    "Project Manager": "product",
    "Cloud Engineer": "devops",
    "Security Engineer": "devops",
    "Mobile Developer": "software-development",
    "Test Engineer": "qa",
}


def _infer_seniority(title: str) -> str:
    t = title.lower()
    if any(w in t for w in ["senior", "sr", "lead", "staff", "principal"]):
        return "Senior"
    if any(w in t for w in ["junior", "jr", "entry", "intern", "trainee"]):
        return "Junior"
    if any(w in t for w in ["mid", "semi-senior", "semi senior", "ssr", "intermediate"]):
        return "Semi-Senior"
    return "Not specified"


async def search_remotive(
    role: str,
    location: str = "argentina",
    max_results: int = 15,
) -> list[dict]:
    jobs = []
    try:
        category = CATEGORY_MAP.get(role, "software-development")
        params = {"limit": max_results, "category": category, "search": role}

        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            resp = await client.get(REMOTIVE_BASE, params=params)
            if resp.status_code != 200:
                logger.warning(f"Remotive HTTP {resp.status_code}")
                return []
            data = resp.json()

        for j in data.get("jobs", []):
            tags = j.get("tags", []) or []
            jobs.append({
                "title": j.get("title", ""),
                "company": j.get("company_name", ""),
                "location": "Remote",
                "source": "Remotive",
                "salary_range": j.get("salary", "") or None,
                "requirements": tags,
                "posting_date": j.get("publication_date", ""),
                "url": j.get("url", ""),
                "seniority": _infer_seniority(j.get("title", "")),
                "modality": "Remoto",
                "description": clean_html_description(j.get("description", "") or ""),
            })
    except Exception as e:
        logger.warning(f"Remotive search error: {e}")
    return jobs[:max_results]
