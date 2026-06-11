import logging
from app.agents.state import JobHunterState
from app.tools.web_scraper import search_all_sources
from app.rag.role_taxonomy import get_search_terms, infer_seniority

logger = logging.getLogger(__name__)


async def job_search_node(state: JobHunterState) -> dict:
    role = state.get("target_role", "")
    location = state.get("target_location", "argentina")
    remote = state.get("target_remote", False)

    # The user already picked a job in the UI — analyze THAT one, don't re-search
    selected = state.get("selected_job") or {}
    if selected.get("title"):
        return {"jobs": [selected], "pipeline_step": 2}

    if not role:
        return {"error": "No target_role specified", "pipeline_step": 1}

    try:
        search_terms = get_search_terms(role, exactitud=0.70)
        primary_query = search_terms[0] if search_terms else role

        jobs = await search_all_sources(primary_query, location, remote)

        if len(jobs) < 3 and len(search_terms) > 1:
            logger.info(f"Only {len(jobs)} jobs with primary query, expanding with taxonomy aliases")
            for alias in search_terms[1:4]:
                extra = await search_all_sources(alias, location, remote, max_results=15)
                jobs.extend(extra)
            seen = set()
            unique = []
            for j in jobs:
                key = (j.get("title", "").lower().strip(), j.get("company", "").lower().strip())
                if key not in seen:
                    seen.add(key)
                    unique.append(j)
            jobs = unique

        for job in jobs:
            if "seniority" not in job or not job.get("seniority"):
                job["seniority"] = infer_seniority(job.get("title", ""))

        return {"jobs": jobs[:10], "pipeline_step": 2}
    except Exception as e:
        logger.error(f"job_search failed: {e}", exc_info=True)
        return {"error": f"job_search failed: {e}", "pipeline_step": 1}
