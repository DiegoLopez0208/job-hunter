import re
import logging
import unicodedata

from app.agents.state import JobHunterState
from app.agents.lang import resolve_language

logger = logging.getLogger(__name__)

# All scorer messages, localized — the whole pipeline output keeps ONE language
MSG = {
    "es": {
        "kw_in_cv": "{m}/{t} keywords del aviso ya están en tu CV",
        "verbs": "{n} verbos de acción detectados",
        "nouns": "{n} logros en estilo sustantivo (mejor reescribirlos como verbos: 'Automaticé…')",
        "metrics": "{n} logros cuantificados (números/porcentajes)",
        "skills": "{n} habilidades listadas en una sección dedicada",
        "contact_ok": "Datos de contacto completos (email, teléfono, LinkedIn)",
        "dates_ok": "Rangos de fechas claros en la experiencia",
        "missing_kw": "Keywords faltantes: {kw}",
        "no_skills": "Agregá una sección de habilidades dedicada",
        "no_bullets": "Usá viñetas (•) para que el ATS parsee mejor",
        "no_email": "Agregá tu dirección de email",
        "no_linkedin": "Agregá tu URL de LinkedIn",
        "no_dates": "Agregá rangos de fechas explícitos (ej. 2022 – Actualidad)",
        "low_match": "Solo {m} de {t} keywords del aviso matchean — alto riesgo de rechazo automático",
        "no_jd_kw": "No se pudieron extraer keywords del aviso — el match por keywords no se evaluó",
        "too_short": "CV muy corto para ATS — agregá más detalle",
        "few_verbs": "Usá más verbos de acción (Lideré, Automaticé, Reduje, Optimicé)",
        "no_metrics": "Agregá números — porcentajes, montos, tamaños de equipo",
        "upload_cv": "Subí tu CV en la barra lateral",
    },
    "en": {
        "kw_in_cv": "{m}/{t} JD keywords already in your CV",
        "verbs": "{n} action verbs detected",
        "nouns": "{n} noun-style achievements (consider rewriting as verbs: 'Automated…')",
        "metrics": "{n} quantified achievements (numbers/percentages)",
        "skills": "{n} skills listed in a dedicated section",
        "contact_ok": "Contact info is complete (email, phone, LinkedIn)",
        "dates_ok": "Clear date ranges in experience",
        "missing_kw": "Missing keywords: {kw}",
        "no_skills": "Add a dedicated skills section",
        "no_bullets": "Add bullet points (•) for better ATS parsing",
        "no_email": "Add your email address",
        "no_linkedin": "Add a LinkedIn URL",
        "no_dates": "Add explicit date ranges (e.g. 2022 – Present)",
        "low_match": "Only {m} of {t} JD keywords matched — high rejection risk",
        "no_jd_kw": "No keywords extracted from the job description — keyword match couldn't be evaluated",
        "too_short": "CV too short for ATS — add more detail",
        "few_verbs": "Use more action verbs (Built, Led, Optimized, Reduced)",
        "no_metrics": "Add numbers — percentages, amounts, team sizes",
        "upload_cv": "Upload CV in sidebar",
    },
}

# Max points per category (sums to 100)
CATEGORY_MAX = {
    "keywords": 30,
    "format": 15,
    "action_verbs": 10,
    "metrics": 10,
    "structure": 10,
    "skills_depth": 10,
    "contact": 5,
    "dates": 5,
    "length": 5,
}


def _fold(text: str) -> str:
    """Lowercase and strip accents so 'diseñé' matches 'disene' (PDF extraction loses accents)."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def _word_match(pattern: str, text: str) -> bool:
    return bool(re.search(r"\b" + re.escape(pattern.lower()) + r"\b", text.lower()))


def _fold_match(pattern: str, folded_text: str) -> bool:
    return bool(re.search(r"\b" + re.escape(_fold(pattern)) + r"\b", folded_text))


_SECTION_HEADERS = {
    "summary": r"RESUMEN|SUMMARY|PROFILE|PERFIL|OBJECTIVE|OBJETIVO",
    "experience": r"EXPERIENCIA|EXPERIENCE|WORK HISTORY|EMPLOYMENT|TRAYECTORIA",
    "education": r"EDUCACI|EDUCATION|FORMACI|ACADEMIC|ESTUDIOS",
    "skills": r"HABILIDADES|SKILLS|TECNOLOG|TECHNOLOG|COMPETENC|HERRAMIENTAS|TOOLS|STACK",
    "certifications": r"CERTIFICACION|CERTIFICATION|CERTIFICADOS|CURSOS|COURSES|LICENCIAS",
}


def _derive_sections(cv_text: str) -> dict:
    """Split the CV text into sections by ALL-CAPS or markdown headers.

    The pipeline state often carries no parsed sections (the frontend only
    sends cv_text), so the scorer derives them itself.
    """
    lines = cv_text.splitlines()
    headers: list[tuple[int, str]] = []
    for i, ln in enumerate(lines):
        s = ln.strip().lstrip("#").strip()
        if not s or len(s) > 60:
            continue
        if ln.strip().startswith("#") or s == s.upper():
            u = _fold(s).upper()
            for key, patt in _SECTION_HEADERS.items():
                if re.search(_fold(patt).upper(), u):
                    headers.append((i, key))
                    break

    sections: dict[str, str] = {}
    for n, (i, key) in enumerate(headers):
        end = headers[n + 1][0] if n + 1 < len(headers) else len(lines)
        if key not in sections:
            sections[key] = "\n".join(lines[i + 1:end]).strip()
    return sections


ACTION_VERBS = [
    # English
    "built", "led", "designed", "implemented", "optimized", "reduced",
    "increased", "deployed", "managed", "architected", "developed",
    "launched", "scaled", "delivered", "automated", "created", "improved",
    "migrated", "monitored", "tested", "executed", "validated", "maintained",
    "coordinated", "integrated",
    # Spanish (accent-folded; matching is accent-insensitive)
    "lidere", "implemente", "automatice", "reduje", "optimice", "disene",
    "desarrolle", "ejecute", "gestione", "coordine", "migre", "valide",
    "monitoree", "cree", "mejore", "construi", "integre", "documente",
    "configure", "entregue", "escale", "automatize",
]

# Noun-style bullets ("Automatización de...", "Desarrollo de...") count at half
# weight: they convey action but ATS guides rank them weaker than verbs.
ACTION_NOUNS = [
    "validacion", "desarrollo", "automatizacion", "monitoreo", "coordinacion",
    "implementacion", "ejecucion", "diseno", "optimizacion", "integracion",
    "migracion", "gestion", "creacion", "mejora", "reduccion", "mantenimiento",
    "deployment", "implementation", "optimization", "automation", "integration",
]

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE_RE = re.compile(r"\+?\d[\d ()\-.]{7,}\d")
_LINKEDIN_RE = re.compile(r"linkedin\.com/", re.IGNORECASE)
_PORTFOLIO_RE = re.compile(r"github\.com|gitlab\.com|behance\.net|portfolio|\bwww\.", re.IGNORECASE)


def _calculate_ats(cv_text: str, jd_keywords: list[str], cv_sections: dict, lang: str = "en") -> dict:
    t = MSG.get(lang, MSG["en"])
    breakdown = {}
    folded_cv = _fold(cv_text)

    matched = [kw for kw in jd_keywords if _fold_match(kw, folded_cv)]
    missing = [kw for kw in jd_keywords if not _fold_match(kw, folded_cv)]

    if jd_keywords:
        breakdown["keywords"] = min(30, round((len(matched) / len(jd_keywords)) * 30))
    else:
        breakdown["keywords"] = 15

    format_score = 0
    for s in ["experience", "education", "skills"]:
        if cv_sections.get(s):
            format_score += 4
    if cv_sections.get("summary"):
        format_score += 2
    if cv_sections.get("certifications"):
        format_score += 1
    breakdown["format"] = min(15, format_score)

    verb_count = sum(1 for v in ACTION_VERBS if _fold_match(v, folded_cv))
    noun_count = sum(1 for n in ACTION_NOUNS if _fold_match(n, folded_cv))
    action_score = verb_count + 0.5 * noun_count
    breakdown["action_verbs"] = min(10, round(action_score * 1.2))

    pattern = (
        r"\d+%|\d+x|\$\d+|\d+\s*million|\d+\s*users|\d+\s*clients"
        r"|\d+\s*proyectos|\d+\s*meses|\d+\s*anos|\d+\s*años|\d+\s*projects"
        r"|\d+\+?\s*(?:casos|cases|endpoints|tickets|defectos|defects|tests|pruebas)"
    )
    metrics_count = len(re.findall(pattern, folded_cv, re.IGNORECASE))
    breakdown["metrics"] = min(10, round(metrics_count * 2))

    has_bullets = bool(re.search(r"[•\-\*]\s+\w", cv_text))
    has_sections = bool(cv_sections.get("experience") and cv_sections.get("skills"))
    breakdown["structure"] = min(10, (5 if has_bullets else 0) + (5 if has_sections else 0))

    skills_text = cv_sections.get("skills", "")
    skill_count = len([s for s in re.split(r"[,|•\n:]+", skills_text) if s.strip()]) if skills_text else 0
    breakdown["skills_depth"] = min(10, round(skill_count * 0.5))

    # Detect actual contact data, not the literal words "email"/"phone"
    contact_score = 0
    if _EMAIL_RE.search(cv_text):
        contact_score += 2
    if _PHONE_RE.search(cv_text):
        contact_score += 1
    if _LINKEDIN_RE.search(cv_text):
        contact_score += 1
    if _PORTFOLIO_RE.search(cv_text):
        contact_score += 1
    breakdown["contact"] = min(5, contact_score)

    has_dates = bool(re.search(
        r"\d{4}\s*[–\-—]\s*(?:\d{4}|actual|presente|present|current)|"
        r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
        r"|january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{4}",
        cv_text, re.IGNORECASE,
    ))
    breakdown["dates"] = 5 if has_dates else 0

    cv_len = len(cv_text)
    breakdown["length"] = 5 if cv_len > 2000 else (3 if cv_len > 1000 else 1)

    return {
        "total": int(round(sum(breakdown.values()))),
        "breakdown": breakdown,
        "keywords_matched": matched[:15],
        "keywords_missing": missing[:15],
        "strengths": [
            t["kw_in_cv"].format(m=len(matched), t=len(jd_keywords)) if matched else None,
            t["verbs"].format(n=verb_count) if verb_count >= 3 else None,
            t["nouns"].format(n=noun_count) if verb_count < 3 and noun_count >= 3 else None,
            t["metrics"].format(n=metrics_count) if metrics_count >= 3 else None,
            t["skills"].format(n=skill_count) if skill_count > 5 else None,
            t["contact_ok"] if contact_score >= 4 else None,
            t["dates_ok"] if has_dates else None,
        ],
        "weaknesses": [
            t["missing_kw"].format(kw=", ".join(missing[:6])) if missing else None,
            t["no_skills"] if not cv_sections.get("skills") else None,
            t["no_bullets"] if not has_bullets else None,
            t["no_email"] if not _EMAIL_RE.search(cv_text) else None,
            t["no_linkedin"] if not _LINKEDIN_RE.search(cv_text) else None,
            t["no_dates"] if not has_dates else None,
        ],
    }


def _check_rejection(cv_text: str, jd_keywords: list[str], result: dict, lang: str = "en") -> list[str]:
    t = MSG.get(lang, MSG["en"])
    flags = []
    matched = result["keywords_matched"]
    if jd_keywords and len(matched) < min(5, len(jd_keywords)) and len(jd_keywords) >= 5:
        flags.append(t["low_match"].format(m=len(matched), t=len(jd_keywords)))
    if len(cv_text) < 1500:
        flags.append(t["too_short"])
    if result["breakdown"]["action_verbs"] < 4:
        flags.append(t["few_verbs"])
    if result["breakdown"]["metrics"] == 0:
        flags.append(t["no_metrics"])
    return flags


async def ats_scorer_node(state: JobHunterState) -> dict:
    cv_text = state.get("cv_text", "")
    jd_keywords = state.get("jd_keywords", [])
    cv_sections = state.get("cv_sections", {})
    lang = resolve_language(state)

    if not cv_text:
        return {
            "ats_score": 0,
            "ats_breakdown": {},
            "ats_flags": [MSG.get(lang, MSG["en"])["upload_cv"]],
            "ats_keywords_matched": [],
            "ats_keywords_missing": [],
            "ats_strengths": [],
            "ats_weaknesses": [],
            "pipeline_step": 5,
        }

    # The state rarely carries parsed sections — derive them from the text,
    # then let any real string sections from the state override.
    sections = _derive_sections(cv_text)
    for k, v in cv_sections.items():
        if isinstance(v, str) and v.strip():
            sections[k] = v

    result = _calculate_ats(cv_text, jd_keywords, sections, lang)
    flags = _check_rejection(cv_text, jd_keywords, result, lang)

    # Normalize per-category points to 0-100 so progress bars are meaningful
    breakdown_pct = {
        k: round(v / CATEGORY_MAX[k] * 100) for k, v in result["breakdown"].items()
    }

    return {
        "ats_score": result["total"],
        "ats_breakdown": breakdown_pct,
        "ats_flags": flags,
        "ats_keywords_matched": result.get("keywords_matched", []),
        "ats_keywords_missing": result.get("keywords_missing", []),
        "ats_strengths": [s for s in result.get("strengths", []) if s],
        "ats_weaknesses": [w for w in result.get("weaknesses", []) if w],
        "pipeline_step": 5,
    }
