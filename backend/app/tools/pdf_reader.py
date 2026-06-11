import re

import pymupdf


def extract_section(text: str, headers: list[str]) -> str:
    pattern = r"(?:^|\n)(" + "|".join(re.escape(h) for h in headers) + r")[\s:]*\n"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return ""
    start = match.end()
    next_section = re.search(
        r"\n(?:SUMMARY|PROFILE|OBJECTIVE|EXPERIENCE|WORK HISTORY|EMPLOYMENT"
        r"|EDUCATION|ACADEMIC|DEGREES"
        r"|SKILLS|TECHNOLOGIES|COMPETENCIES"
        r"|ACHIEVEMENTS|ACCOMPLISHMENTS|PROJECTS"
        r"|LANGUAGES|IDIOMAS"
        r"|CERTIFICATIONS|CERTIFICATES|COURSES"
        r"|REFERENCES)\b",
        text[start:],
        re.IGNORECASE,
    )
    end = start + next_section.start() if next_section else len(text)
    return text[start:end].strip()


def calculate_years(text: str) -> float:
    patterns = [
        r"(\d+)\+?\s*(?:years?|años?)\s*(?:of\s*)?(?:experience|experiencia)",
        r"(?:experience|experiencia)[:\s]*(\d+)\+?\s*(?:years?|años?)",
    ]
    for p in patterns:
        match = re.search(p, text, re.IGNORECASE)
        if match:
            return float(match.group(1))
    return 0.0


def parse_cv_pdf(file_path: str) -> dict:
    doc = pymupdf.open(file_path)
    full_text = "\n".join([page.get_text() for page in doc])

    sections = {
        "summary": extract_section(full_text, ["SUMMARY", "PROFILE", "OBJECTIVE", "SUMMARY"]),
        "experience": extract_section(full_text, ["EXPERIENCE", "WORK HISTORY", "EMPLOYMENT", "EXPERIENCIA LABORAL"]),
        "education": extract_section(full_text, ["EDUCATION", "ACADEMIC", "DEGREES", "FORMACIÓN", "EDUCACIÓN"]),
        "skills": extract_section(full_text, ["SKILLS", "TECHNOLOGIES", "COMPETENCIES", "HABILIDADES", "TECNOLOGÍAS"]),
        "achievements": extract_section(full_text, ["ACHIEVEMENTS", "ACCOMPLISHMENTS", "PROJECTS", "LOGROS", "PROYECTOS"]),
        "languages": extract_section(full_text, ["LANGUAGES", "IDIOMAS"]),
        "certifications": extract_section(full_text, ["CERTIFICATIONS", "CERTIFICATES", "COURSES", "CERTIFICACIONES", "CURSOS"]),
    }

    sections["years_experience"] = calculate_years(full_text)
    sections["full_text"] = full_text

    return sections
