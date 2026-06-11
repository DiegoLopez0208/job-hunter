import asyncio
import logging
import math
import random
import re
from datetime import datetime, timezone
from urllib.parse import quote_plus, urlparse

import httpx
from bs4 import BeautifulSoup
from app.config import settings

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
]


async def _scrape_page(url: str, params: dict = None) -> str:
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    async with httpx.AsyncClient(timeout=settings.search_timeout, follow_redirects=True) as client:
        await asyncio.sleep(random.uniform(0.5, settings.scraping_delay))
        resp = await client.get(url, params=params, headers=headers)
        resp.raise_for_status()
        return resp.text


def _safe_href(card, selector: str = "a", attr: str = "href") -> str:
    el = card.select_one(selector)
    if el:
        return el.get(attr, "")
    return ""


async def search_bumeran(role: str, location: str = "argentina", max_results: int = 20) -> list[dict]:
    jobs = []
    try:
        query = quote_plus(role)
        url = f"https://www.bumeran.com.ar/empleos-busqueda-{query}.html"
        html = await _scrape_page(url)
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select('[data-id="job-card"], .sc-eBMFzZ, article')[:max_results]
        for card in cards:
            title_el = card.select_one("h2, h3, .sc-fXSgeo")
            company_el = card.select_one(".sc-gsFSXq, .sc-eqUAAy")
            location_el = card.select_one(".sc-dcJsrY, .sc-gsFSXq")
            if title_el:
                jobs.append({
                    "title": title_el.get_text(strip=True),
                    "company": company_el.get_text(strip=True) if company_el else "",
                    "location": location_el.get_text(strip=True) if location_el else location,
                    "source": "Bumeran",
                    "salary_range": None,
                    "requirements": [],
                    "posting_date": datetime.now(timezone.utc).isoformat(),
                    "url": _safe_href(card),
                })
    except Exception as e:
        logger.warning(f"Bumeran scrape error: {e}")
    return jobs[:max_results]


async def search_computrabajo(role: str, location: str = "argentina", max_results: int = 20) -> list[dict]:
    jobs = []
    try:
        query = quote_plus(role)
        url = f"https://ar.computrabajo.com/ofertas-de-trabajo/?q={query}"
        html = await _scrape_page(url)
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select(".box_border, .iO, .bClick, article")[:max_results]
        for card in cards:
            title_el = card.select_one("h2, h1, .tO")
            company_el = card.select_one(".cO, .dO, .fc_e")
            if title_el:
                jobs.append({
                    "title": title_el.get_text(strip=True),
                    "company": company_el.get_text(strip=True) if company_el else "",
                    "location": location,
                    "source": "Computrabajo",
                    "salary_range": None,
                    "requirements": [],
                    "posting_date": datetime.now(timezone.utc).isoformat(),
                    "url": _safe_href(card, "a.js-o-link") or _safe_href(card),
                })
    except Exception as e:
        logger.warning(f"Computrabajo scrape error: {e}")
    return jobs[:max_results]


async def search_linkedin(role: str, location: str = "Argentina", max_results: int = 20) -> list[dict]:
    jobs = []
    try:
        query = quote_plus(f"{role} {location}")
        url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={query}&location={location}&f_TPR=r604800&position=1&pageNum=0"
        html = await _scrape_page(url)
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select(".base-card")[:max_results]
        for card in cards:
            title_el = card.select_one(".base-search-card__title, h3")
            company_el = card.select_one(".base-search-card__subtitle, h4")
            location_el = card.select_one(".job-search-card__location")
            date_el = card.select_one("time")
            if title_el:
                posting_date = datetime.now(timezone.utc).isoformat()
                if date_el and date_el.get("datetime"):
                    posting_date = date_el["datetime"]
                jobs.append({
                    "title": title_el.get_text(strip=True),
                    "company": company_el.get_text(strip=True) if company_el else "",
                    "location": location_el.get_text(strip=True) if location_el else location,
                    "source": "LinkedIn",
                    "salary_range": None,
                    "requirements": [],
                    "posting_date": posting_date,
                    "url": _safe_href(card),
                })
    except Exception as e:
        logger.warning(f"LinkedIn scrape error: {e}")
    return jobs[:max_results]


def _normalize_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url)
    path = re.sub(r"/+$", "", parsed.path)
    return f"{parsed.netloc}{path}".lower()


def score_freshness(jobs: list[dict]) -> list[dict]:
    now = datetime.now(timezone.utc)
    for job in jobs:
        try:
            posted = datetime.fromisoformat(job["posting_date"].replace("Z", "+00:00"))
            days_old = (now - posted).days
        except Exception:
            days_old = 999

        if days_old <= 2:
            job["freshness_score"] = 100
        elif days_old <= 7:
            job["freshness_score"] = 100 - (days_old - 2) * 10
        elif days_old <= 30:
            job["freshness_score"] = max(20, 50 - days_old)
        else:
            job["freshness_score"] = max(0, 20)

    return sorted(jobs, key=lambda j: j["freshness_score"], reverse=True)


def _deduplicate_jobs(jobs: list[dict]) -> list[dict]:
    seen_urls = set()
    seen_titles = set()
    unique = []
    for job in jobs:
        url_key = _normalize_url(job.get("url", ""))
        title_key = (job.get("title", "").lower().strip(), job.get("company", "").lower().strip())
        if url_key and url_key in seen_urls:
            continue
        if title_key in seen_titles:
            continue
        if url_key:
            seen_urls.add(url_key)
        seen_titles.add(title_key)
        unique.append(job)
    return unique


SOURCE_PRIORITY = {"LinkedIn": 0, "Remotive": 1, "Bumeran": 2, "Greenhouse": 3, "Lever": 4, "Computrabajo": 5}


async def search_all_sources(
    role: str,
    location: str = "argentina",
    remote: bool = False,
    max_results: int = 50,
) -> list[dict]:
    from app.tools.sources.remotive import search_remotive
    from app.tools.sources.greenhouse import search_greenhouse
    from app.tools.sources.lever import search_lever

    num_sources = 6
    per_source = math.ceil(max_results / num_sources)
    loc_display = "Argentina" if location == "argentina" else location

    results = await asyncio.gather(
        search_linkedin(role, loc_display, per_source),
        search_bumeran(role, location, per_source),
        search_computrabajo(role, location, per_source),
        search_remotive(role, location, per_source),
        search_greenhouse(role, location, per_source),
        search_lever(role, location, per_source),
        return_exceptions=True,
    )

    all_jobs = []
    for result in results:
        if isinstance(result, list):
            all_jobs.extend(result)
        elif isinstance(result, Exception):
            logger.warning(f"Source search error: {result}")

    all_jobs = _deduplicate_jobs(all_jobs)

    if remote:
        all_jobs = [
            j for j in all_jobs
            if "remote" in j.get("location", "").lower()
            or "remoto" in j.get("location", "").lower()
            or j.get("modality", "").lower() in ("remoto", "remote")
        ]

    all_jobs.sort(
        key=lambda j: (
            j.get("freshness_score", 0),
            SOURCE_PRIORITY.get(j.get("source", ""), 99),
        ),
        reverse=False,
    )
    all_jobs = score_freshness(all_jobs)
    return all_jobs[:max_results]
