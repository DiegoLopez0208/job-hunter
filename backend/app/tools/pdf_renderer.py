"""Structured CV/letter rendering: HTML templates printed to PDF with Chromium.

The canonical input is the structured CV dict (the same JSON schema the
/cv/generate prompt produces). Free text is first converted to that schema
by the LLM instead of being re-parsed with layout heuristics, so any CV
format renders correctly and Spanish accents are restored by the model.

Every public function falls back to the legacy fpdf renderer (pdf_builder)
when the LLM or Chromium are unavailable, so PDF export never breaks.
"""

import json
import logging
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.agents.llm_utils import _invoke_llm, _safe_json_parse
from app.tools import pdf_builder

logger = logging.getLogger(__name__)

_env = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent.parent / "templates"),
    autoescape=select_autoescape(("html",)),
)

_MD_MARKS_RE = re.compile(r"\*\*|__|```")
_LEAD_BULLET_RE = re.compile(r"^[•\-\*▸▪‣]\s*")

SECTION_LABELS = {
    "es": {
        "summary": "Resumen Profesional",
        "experience": "Experiencia Laboral",
        "education": "Educación",
        "skills": "Habilidades Técnicas",
        "languages": "Idiomas",
        "certifications": "Certificaciones",
    },
    "en": {
        "summary": "Professional Summary",
        "experience": "Professional Experience",
        "education": "Education",
        "skills": "Technical Skills",
        "languages": "Languages",
        "certifications": "Certifications",
    },
}

_ES_MARKERS = ("experiencia", "habilidades", "educación", "educacion", "idiomas", "resumen")


def _clean(value) -> str:
    text = _MD_MARKS_RE.sub("", str(value)).strip()
    return _LEAD_BULLET_RE.sub("", text)


def _clean_list(values) -> list[str]:
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list):
        return []
    return [_clean(v) for v in values if str(v).strip()]


def _detect_lang(data: dict) -> str:
    lang = str(data.get("language", "")).lower()
    if lang.startswith(("es", "span")):
        return "es"
    if lang.startswith("en"):
        return "en"
    blob = json.dumps(data, ensure_ascii=False).lower()
    return "es" if any(m in blob for m in _ES_MARKERS) else "en"


def _template_context(data: dict) -> dict:
    lang = _detect_lang(data)

    contact = data.get("contact") or {}
    if isinstance(contact, str):
        contact_parts = [_clean(contact)]
    else:
        contact_parts = [
            _clean(contact[k]) for k in ("email", "phone", "location", "linkedin") if contact.get(k)
        ]

    experience = []
    for exp in data.get("experience") or []:
        if not isinstance(exp, dict):
            continue
        experience.append({
            "title": _clean(exp.get("title", "")),
            "company": _clean(exp.get("company", "")),
            "location": _clean(exp.get("location", "")),
            "dates": _clean(exp.get("dates", "")),
            "bullets": _clean_list(exp.get("bullets")),
        })

    education = []
    for edu in data.get("education") or []:
        if not isinstance(edu, dict):
            continue
        education.append({
            "degree": _clean(edu.get("degree", "")),
            "school": _clean(edu.get("school", "")),
            "year": _clean(edu.get("year", "")),
            "details": _clean(edu.get("details", "")),
        })

    skills = data.get("skills")
    skill_rows, skills_flat = [], ""
    if isinstance(skills, dict):
        for category, items in skills.items():
            cleaned = _clean_list(items)
            if cleaned:
                skill_rows.append({
                    "label": _clean(category).replace("_", " ").title(),
                    "value": " | ".join(cleaned),
                })
    elif skills:
        skills_flat = " · ".join(_clean_list(skills))

    extra_sections = []
    for extra in data.get("extra_sections") or []:
        if not isinstance(extra, dict) or not extra.get("title"):
            continue
        extra_sections.append({
            "title": _clean(extra["title"]),
            "bullets": _clean_list(extra.get("bullets")),
            "text": _clean(extra.get("text", "")),
        })

    return {
        "lang": lang,
        "labels": SECTION_LABELS[lang],
        "name": _clean(data.get("name", "")) or "Candidate",
        "headline": _clean(data.get("headline", "")),
        "contact_parts": contact_parts,
        "summary": _clean(data.get("summary", "")),
        "experience": experience,
        "education": education,
        "skill_rows": skill_rows,
        "skills_flat": skills_flat,
        "extra_sections": extra_sections,
        "languages": " | ".join(_clean_list(data.get("languages"))),
        "certifications": _clean_list(data.get("certifications")),
    }


async def _html_to_pdf(html: str, margin_mm: int = 13) -> bytes:
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(html, wait_until="load")
            return await page.pdf(
                format="A4",
                print_background=True,
                margin={k: f"{margin_mm}mm" for k in ("top", "bottom", "left", "right")},
            )
        finally:
            await browser.close()


async def build_cv_pdf_from_data(data: dict, banner: str | None = None) -> bytes:
    html = _env.get_template("cv.html").render(banner=banner, **_template_context(data))
    return await _html_to_pdf(html)


CV_STRUCTURE_PROMPT = """Convert this CV text into structured JSON. This is a TRANSCRIPTION task: copy the content EXACTLY as written — do not invent, rewrite, summarize, merge, or omit anything.

CV TEXT:
{cv_text}

Return a JSON object with this structure (omit a key only if the CV has no such content):
{{
  "language": "es" or "en",
  "name": "Full Name",
  "headline": "professional title shown under the name, if present",
  "contact": {{"email": "", "phone": "", "location": "", "linkedin": ""}},
  "summary": "the profile/summary text",
  "experience": [
    {{"title": "Job Title", "company": "Company", "location": "City, Country", "dates": "date range as written", "bullets": ["each bullet/responsibility as written"]}}
  ],
  "education": [
    {{"degree": "Degree", "school": "Institution", "year": "years", "details": "extra details if any"}}
  ],
  "skills": {{"Category Name": ["item", "item"]}} or ["item", "item"] if the CV has no categories,
  "languages": ["Language (level)"],
  "certifications": ["Certification - Issuer"],
  "extra_sections": [
    {{"title": "Section title as written (e.g. Proyectos, Logros)", "bullets": ["..."], "text": "use instead of bullets for prose sections"}}
  ]
}}

RULES:
1. Copy text verbatim. The ONLY corrections allowed are obvious text-extraction damage: missing Spanish accents ("ano" -> "año", "educacion" -> "educación") and broken encoding.
2. Keep EVERY experience entry and EVERY bullet. Never add skills, metrics, or words that are not in the text.
3. "bullets" items are plain strings with no leading bullet characters and no markdown.
4. Put any section that does not fit the schema (projects, achievements, references, etc.) into "extra_sections" so nothing is lost.
5. Return ONLY raw JSON, no markdown fences, no explanations."""

CV_STRUCTURE_SYSTEM = "You convert CV text into structured JSON faithfully, preserving all content verbatim. Always return valid JSON."


def _looks_complete(data, source_text: str) -> bool:
    if not isinstance(data, dict) or not _clean(data.get("name", "")):
        return False
    if not any(data.get(k) for k in ("experience", "summary", "education", "skills")):
        return False
    # Guard against the model silently dropping most of the document
    volume = len(json.dumps(data, ensure_ascii=False))
    return volume >= 0.25 * len(source_text)


async def structure_cv_text(text: str, model_id: str | None = None) -> dict | None:
    """Convert raw CV text into the structured schema. None if unusable."""
    try:
        content = await _invoke_llm(
            CV_STRUCTURE_PROMPT.format(cv_text=text[:12000]),
            system_msg=CV_STRUCTURE_SYSTEM,
            model_id=model_id,
            timeout=90,  # full-CV JSON takes reasoning models well past the 30s default
        )
    except Exception as e:
        logger.warning(f"CV structuring LLM call failed: {e}")
        return None

    data = _safe_json_parse(content)
    if not _looks_complete(data, text):
        logger.warning("CV structuring returned incomplete data, discarding")
        return None
    return data


CV_ADAPT_PROMPT = """You are tailoring a candidate's FULL CV for a specific job application. Rewrite it to maximize fit and ATS keyword match while staying truthful.

TARGET JOB: {job_title} at {company}
KEYWORDS TO INJECT NATURALLY: {keywords}
JOB DESCRIPTION (may be empty):
{job_description}

CANDIDATE'S CURRENT CV:
{cv_text}

{language_rule}

NEVER RULES (CRITICAL):
- NEVER invent jobs, employers, degrees, certifications, or languages not in the CV
- NEVER exaggerate seniority (if the CV says Semi-Senior, do not write Senior)
- NEVER drop or merge experience/education entries — keep EVERY one
- NEVER copy job-description phrases verbatim — rephrase naturally, first-person professional tone

ADAPTATION TASKS — make this CV RICH and COMPLETE:
1. Rewrite the summary: 4-6 sentences targeted at the job, packed with keywords and concrete achievements.
2. Rewrite EVERY position with 5-8 detailed bullets: Action verb + task/technology + quantified result (use realistic estimates from context when the CV gives no number).
3. Set "headline" to a professional title aligned with the target role (without inflating seniority).
4. Inject the keywords naturally wherever the candidate plausibly has that skill; reorder bullets/skills so the most job-relevant appear first.
5. Organize skills into categories. Expand education/certifications with the details present in the CV.
6. Put any content that fits no other key into "extra_sections" so NOTHING from the CV is lost.

Return ONLY raw JSON with this structure (omit a key only if the CV has no such content):
{{
  "language": "es" or "en",
  "name": "Full Name",
  "headline": "professional title",
  "contact": {{"email": "", "phone": "", "location": "", "linkedin": ""}},
  "summary": "...",
  "experience": [
    {{"title": "Job Title", "company": "Company", "location": "City, Country", "dates": "date range", "bullets": ["..."]}}
  ],
  "education": [
    {{"degree": "Degree", "school": "Institution", "year": "years", "details": "..."}}
  ],
  "skills": {{"Category Name": ["item", "item"]}},
  "languages": ["Language (level)"],
  "certifications": ["Certification - Issuer"],
  "extra_sections": [{{"title": "...", "bullets": ["..."], "text": "..."}}]
}}"""

CV_ADAPT_SYSTEM = "You are a professional ATS CV writer. Tailor complete CVs to job offers truthfully — never invent experience. Always return valid JSON."


_LANG_RULES = {
    "es": (
        "TARGET LANGUAGE: Spanish (español). Write the ENTIRE CV in Spanish — every header, "
        "bullet, and category. If the source CV is in another language, TRANSLATE all content "
        "into natural professional Spanish. Use correct characters (ñ, á, é, í, ó, ú) and "
        "en-dash – for date ranges. Keep proper nouns, company names and technology names as-is. "
        "NEVER mix languages."
    ),
    "en": (
        "TARGET LANGUAGE: English. Write the ENTIRE CV in English — every header, bullet, and "
        "category. If the source CV is in another language, TRANSLATE all content into natural "
        "professional English. Keep proper nouns, company names and technology names as-is. "
        "NEVER mix languages."
    ),
    "": (
        "Respond in the SAME LANGUAGE as the CV, with correct Spanish characters "
        "(ñ, á, é, í, ó, ú) and en-dash – for date ranges. NEVER mix languages."
    ),
}


async def adapt_cv_structured(
    text: str,
    job_title: str,
    company: str = "",
    keywords: list[str] | None = None,
    job_description: str = "",
    target_language: str = "",
    model_id: str | None = None,
) -> dict | None:
    """Adapt the full CV to a job and return the structured schema. None if unusable."""
    try:
        content = await _invoke_llm(
            CV_ADAPT_PROMPT.format(
                job_title=job_title,
                company=company or "the company",
                keywords=", ".join((keywords or [])[:12]) or "none provided",
                job_description=job_description[:2500] or "(not provided)",
                language_rule=_LANG_RULES.get(target_language, _LANG_RULES[""]),
                cv_text=text[:12000],
            ),
            system_msg=CV_ADAPT_SYSTEM,
            model_id=model_id,
            max_tokens=6000,
            timeout=120,  # rewriting a full CV is the heaviest LLM task in the app
        )
    except Exception as e:
        logger.warning(f"CV adapt LLM call failed: {e}")
        return None

    data = _safe_json_parse(content)
    if not _looks_complete(data, text):
        logger.warning("CV adapt returned incomplete data, discarding")
        return None
    return data


async def build_cv_pdf_from_text(
    text: str,
    banner: str | None = None,
    summary_override: str | None = None,
    model_id: str | None = None,
) -> bytes:
    """Structure free CV text with the LLM and render it; fpdf as fallback."""
    data = await structure_cv_text(text, model_id=model_id)
    if data:
        if summary_override:
            data["summary"] = summary_override
        try:
            return await build_cv_pdf_from_data(data, banner=banner)
        except Exception as e:
            logger.warning(f"Chromium CV render failed, using fpdf fallback: {e}")
    return pdf_builder.build_cv_pdf(text, banner=banner, summary_block=summary_override)


async def build_letter_pdf(text: str) -> bytes:
    """Render a cover letter from plain text; fpdf as fallback."""
    try:
        text = pdf_builder.fix_spanish_accents(text)
        paragraphs = []
        for para in re.split(r"\n\s*\n", text.strip()):
            if not para.strip():
                continue
            single = para.replace("\n", " ").strip()
            # Short blocks (greeting, sign-off + name) keep their own line breaks
            if len(single) < 80:
                paragraphs.append({"lines": [_clean(ln) for ln in para.split("\n")], "justify": False})
            else:
                paragraphs.append({"lines": [_clean(single)], "justify": True})
        html = _env.get_template("letter.html").render(paragraphs=paragraphs)
        return await _html_to_pdf(html, margin_mm=22)
    except Exception as e:
        logger.warning(f"Chromium letter render failed, using fpdf fallback: {e}")
        return pdf_builder.build_letter_pdf(text)
