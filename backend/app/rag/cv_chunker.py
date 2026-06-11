import logging
import re

logger = logging.getLogger(__name__)

SECTION_PATTERNS = [
    (re.compile(r"^(?:RESUMEN|SUMMARY|PERFIL|PROFILE|PROFESIONAL|PROFESSIONAL)\s", re.I | re.M), "summary"),
    (re.compile(r"^(?:EXPERIENCIA|EXPERIENCE|EXPERIENCIA LABORAL|WORK EXPERIENCE|HISTORIAL)\s", re.I | re.M), "experience"),
    (re.compile(r"^(?:EDUCACION|EDUCATION|FORMACION|ACADEMIC|STUDIES|ESTUDIOS)\s", re.I | re.M), "education"),
    (re.compile(r"^(?:SKILLS|HABILIDADES|COMPETENCIAS|TECNOLOGIAS|TECHNOLOGIES|TECH STACK|STACK)\s", re.I | re.M), "skills"),
    (re.compile(r"^(?:CERTIFICACIONES|CERTIFICATIONS|CERTIFICADOS|CREDENTIALS)\s", re.I | re.M), "certifications"),
    (re.compile(r"^(?:PROYECTOS|PROJECTS|PORTAFOLIO|PORTFOLIO)\s", re.I | re.M), "projects"),
    (re.compile(r"^(?:IDIOMAS|LANGUAGES|LENGUAGES)\s", re.I | re.M), "languages"),
    (re.compile(r"^(?:HERRAMIENTAS|TOOLS|SOFTWARE|PLATAFORMAS)\s", re.I | re.M), "tools"),
]

SECTION_ALIASES = {
    "perfil": "summary",
    "resumen profesional": "summary",
    "perfil profesional": "summary",
    "experiencia laboral": "experience",
    "historial laboral": "experience",
    "work experience": "experience",
    "formacion academica": "education",
    "estudios": "education",
    "academic background": "education",
    "competencias": "skills",
    "habilidades": "skills",
    "tecnologias": "skills",
    "tech stack": "skills",
    "certificaciones": "certifications",
    "certificados": "certifications",
    "proyectos": "projects",
    "portafolio": "projects",
    "idiomas": "languages",
    "lenguajes": "languages",
    "herramientas": "tools",
    "plataformas": "tools",
}

BULLET_RE = re.compile(r"^[•\-\*\u2022\u2023\u25E6\u2043\u2212]\s*", re.M)


def chunk_cv_by_sections(cv_text: str, chunk_size: int = 800) -> list[dict]:
    sections = _split_sections(cv_text)
    chunks = []

    for section_name, section_text in sections.items():
        section_text = _normalize_bullets(section_text)
        if len(section_text) <= chunk_size:
            chunks.append({
                "section": section_name,
                "text": f"[{section_name}]\n{section_text.strip()}",
            })
        else:
            paragraphs = re.split(r"\n\n+", section_text)
            current = ""
            for para in paragraphs:
                candidate = f"{current}\n\n{para}".strip() if current else para
                if len(candidate) <= chunk_size:
                    current = candidate
                else:
                    if current:
                        chunks.append({
                            "section": section_name,
                            "text": f"[{section_name}]\n{current.strip()}",
                        })
                    current = para
            if current:
                chunks.append({
                    "section": section_name,
                    "text": f"[{section_name}]\n{current.strip()}",
                })

    return chunks


def _split_sections(cv_text: str) -> dict[str, str]:
    lines = cv_text.split("\n")
    sections = {}
    current_section = "header"
    current_text = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            current_text.append(line)
            continue

        detected_section = _detect_section_header(stripped)
        if detected_section:
            if current_text:
                sections[current_section] = "\n".join(current_text).strip()
            current_section = detected_section
            current_text = []
        else:
            current_text.append(line)

    if current_text:
        sections[current_section] = "\n".join(current_text).strip()

    return sections


def _detect_section_header(line: str) -> str | None:
    clean = line.strip().rstrip(":").rstrip("—").rstrip("–")
    clean_lower = clean.lower()

    for alias, canonical in SECTION_ALIASES.items():
        if clean_lower == alias or clean_lower.startswith(alias):
            return canonical

    if clean.isupper() and len(clean) > 3:
        for pattern, section_name in SECTION_PATTERNS:
            if pattern.search(clean):
                return section_name
        return None

    for pattern, section_name in SECTION_PATTERNS:
        if pattern.match(clean):
            return section_name

    return None


def _normalize_bullets(text: str) -> str:
    return BULLET_RE.sub("• ", text)


def extract_section_metadata(chunk_text: str) -> dict:
    match = re.match(r"^\[([^\]]+)\]\n", chunk_text)
    if match:
        return {"section": match.group(1)}
    return {"section": "unknown"}
