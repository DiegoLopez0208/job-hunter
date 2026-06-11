import logging
from typing import Optional

logger = logging.getLogger(__name__)

GENERIC_STOPWORDS = {
    "engineer", "developer", "senior", "junior", "lead", "manager",
    "director", "software", "and", "or", "de", "en", "head", "staff",
    "principal", "independent", "specialist", "consultant", "analyst",
    "the", "for", "with", "in", "of", "to", "a", "an",
}

ROLE_TAXONOMY = {
    "QA Automation Engineer": {
        0: [],
        1: ["QA Automation", "QA Engineer", "Software Tester", "Quality Assurance"],
        2: ["SDET", "Test Automation", "QA Lead", "Test Engineer", "Automation Engineer"],
        3: ["Python Developer", "Backend Developer", "DevOps Engineer", "Software Engineer"],
        4: ["Full Stack Developer", "AI Engineer", "Data Engineer", "Frontend Developer"],
    },
    "QA Engineer": {
        0: [],
        1: ["QA", "Quality Assurance", "Software Tester"],
        2: ["QA Automation Engineer", "SDET", "Test Automation", "QA Lead", "Test Engineer"],
        3: ["Python Developer", "Backend Developer", "DevOps Engineer"],
        4: ["Full Stack Developer", "AI Engineer", "Data Engineer", "Frontend Developer"],
    },
    "SDET": {
        0: [],
        1: ["Software Development Engineer in Test", "Test Automation Engineer"],
        2: ["QA Automation Engineer", "QA Engineer", "Automation Engineer", "Test Engineer"],
        3: ["Python Developer", "Backend Developer", "DevOps Engineer"],
        4: ["Full Stack Developer", "AI Engineer", "Data Engineer"],
    },
    "QA Lead": {
        0: [],
        1: ["QA Manager", "Head of QA", "Test Lead", "QA Director"],
        2: ["QA Engineer", "QA Automation Engineer", "SDET", "Test Manager"],
        3: ["Python Developer", "Backend Developer", "Engineering Manager"],
        4: ["Full Stack Developer", "DevOps Engineer", "AI Engineer"],
    },
    "AI Engineer": {
        0: [],
        1: ["ML Engineer", "Machine Learning Engineer", "Artificial Intelligence Engineer"],
        2: ["Data Scientist", "Deep Learning Engineer", "NLP Engineer", "AI Researcher"],
        3: ["Python Developer", "Data Engineer", "Backend Developer"],
        4: ["Full Stack Developer", "DevOps Engineer", "QA Engineer"],
    },
    "Python Developer": {
        0: [],
        1: ["Python Engineer", "Backend Python", "Python Backend Developer"],
        2: ["Backend Developer", "Full Stack Developer", "Django Developer", "FastAPI Developer"],
        3: ["AI Engineer", "Data Engineer", "DevOps Engineer", "SDET"],
        4: ["QA Engineer", "Frontend Developer", "QA Lead"],
    },
    "Full Stack Developer": {
        0: [],
        1: ["Full Stack Engineer", "Fullstack Developer", "Fullstack Engineer"],
        2: ["Frontend Developer", "Backend Developer", "Web Developer", "Python Developer"],
        3: ["AI Engineer", "DevOps Engineer", "Data Engineer"],
        4: ["QA Engineer", "QA Automation Engineer", "SDET"],
    },
    "Backend Developer": {
        0: [],
        1: ["Backend Engineer", "Back-end Developer", "Back-end Engineer"],
        2: ["Python Developer", "Full Stack Developer", "API Developer", "Node.js Developer"],
        3: ["AI Engineer", "Data Engineer", "DevOps Engineer", "SDET"],
        4: ["QA Engineer", "QA Automation Engineer", "Frontend Developer"],
    },
    "DevOps Engineer": {
        0: [],
        1: ["SRE", "Platform Engineer", "Infrastructure Engineer", "Cloud Engineer"],
        2: ["Site Reliability Engineer", "Systems Engineer", "Build Engineer", "Release Engineer"],
        3: ["Backend Developer", "Python Developer", "Data Engineer"],
        4: ["Full Stack Developer", "AI Engineer", "QA Engineer"],
    },
    "Data Engineer": {
        0: [],
        1: ["Data Pipeline Engineer", "ETL Engineer", "Data Platform Engineer"],
        2: ["Data Scientist", "Analytics Engineer", "Database Engineer", "BI Engineer"],
        3: ["Python Developer", "Backend Developer", "DevOps Engineer", "AI Engineer"],
        4: ["Full Stack Developer", "QA Engineer"],
    },
}

EXACTITUD_TO_LEVEL = [
    (0.90, 0),
    (0.70, 1),
    (0.45, 2),
    (0.20, 3),
    (0.00, 4),
]


def exactitud_to_max_level(exactitud: float) -> int:
    for threshold, level in EXACTITUD_TO_LEVEL:
        if exactitud >= threshold:
            return level
    return 4


def get_search_terms(role: str, exactitud: float = 0.70) -> list[str]:
    max_level = exactitud_to_max_level(exactitud)
    taxonomy = ROLE_TAXONOMY.get(role, {})

    if not taxonomy:
        return [role]

    terms = [role]
    for level in range(1, max_level + 1):
        aliases = taxonomy.get(level, [])
        terms.extend(aliases)

    return terms


def get_match_keywords(role: str, exactitud: float = 0.70) -> tuple[list[str], list[str]]:
    max_level = exactitud_to_max_level(exactitud)
    taxonomy = ROLE_TAXONOMY.get(role, {})

    if not taxonomy:
        role_lower = role.lower()
        discriminating = [w for w in role_lower.split() if len(w) > 2 and w not in GENERIC_STOPWORDS]
        return discriminating, [role_lower]

    discriminating = set()
    full_aliases = []

    role_words = [w.lower() for w in role.split() if len(w) > 2 and w.lower() not in GENERIC_STOPWORDS]
    discriminating.update(role_words)
    full_aliases.append(role.lower())

    for level in range(1, max_level + 1):
        for alias in taxonomy.get(level, []):
            alias_lower = alias.lower()
            full_aliases.append(alias_lower)
            words = [w for w in alias_lower.split() if len(w) > 2 and w not in GENERIC_STOPWORDS]
            discriminating.update(words)

    return list(discriminating), full_aliases


def expand_search_query(role: str, exactitud: float = 0.70) -> str:
    terms = get_search_terms(role, exactitud)
    if len(terms) <= 1:
        return role
    return " OR ".join(f'"{t}"' for t in terms[:6])


SENIORITY_SCALE = {
    "junior": 1,
    "trainee": 1,
    "intern": 1,
    "semi-senior": 2,
    "ssr": 2,
    "mid": 2,
    "intermediate": 2,
    "senior": 3,
    "sr": 3,
    "lead": 4,
    "staff": 5,
    "principal": 5,
}


def infer_seniority(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ["senior", "sr ", "lead", "staff", "principal"]):
        return "Senior"
    if any(w in t for w in ["junior", "jr ", "entry", "intern", "trainee"]):
        return "Junior"
    if any(w in t for w in ["mid", "semi-senior", "semi senior", "ssr", "intermediate"]):
        return "Semi-Senior"
    return "Not specified"


def match_seniority(cv_seniority: str, job_seniority: str) -> int:
    cv_level = SENIORITY_SCALE.get(cv_seniority.lower(), 2)
    job_level = SENIORITY_SCALE.get(job_seniority.lower(), 2)
    distance = abs(cv_level - job_level)
    if distance == 0:
        return 100
    if distance == 1:
        return 70
    return 30
