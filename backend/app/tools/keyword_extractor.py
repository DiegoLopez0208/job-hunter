import re


def extract_keywords_from_jd(jd_text: str, top_n: int = 15) -> list[str]:
    try:
        from keybert import KeyBERT
        kw_model = KeyBERT(model="paraphrase-multilingual-MiniLM-L12-v2")
        keywords = kw_model.extract_keywords(
            jd_text,
            keyphrase_ngram_range=(1, 3),
            stop_words="english",
            top_n=top_n,
            use_maxsum=True,
            diversity=0.5,
        )
        return [kw[0].lower() for kw in keywords]
    except ImportError:
        pass

    return _heuristic_extract(jd_text, top_n)


def _heuristic_extract(text: str, top_n: int = 15) -> list[str]:
    tech_keywords = [
        "python", "javascript", "typescript", "java", "go", "rust", "c#", "ruby", "php",
        "react", "angular", "vue", "next.js", "node.js", "django", "flask", "fastapi",
        "sql", "postgresql", "mongodb", "redis", "elasticsearch", "kafka", "rabbitmq",
        "docker", "kubernetes", "terraform", "aws", "azure", "gcp", "ci/cd",
        "git", "agile", "scrum", "kanban", "jira", "figma",
        "machine learning", "deep learning", "nlp", "computer vision", "data science",
        "leadership", "communication", "teamwork", "problem solving",
        "cloud", "microservices", "api", "rest", "graphql", "grpc",
        "linux", "bash", "devops", "mlops", "testing", "tdd",
    ]

    text_lower = text.lower()
    found = []
    for kw in tech_keywords:
        if kw in text_lower:
            found.append(kw)
        if len(found) >= top_n:
            break
    return found


def count_keyword_density(text: str, keywords: list[str]) -> dict:
    text_lower = text.lower()
    return {kw: text_lower.count(kw.lower()) for kw in keywords}


def extract_skills_from_text(text: str) -> list[str]:
    return extract_keywords_from_jd(text, top_n=20)


def extract_years_from_jd(jd_text: str) -> float:
    pattern = r"(\d+)\+?\s*(?:years?|años?)\s*(?:of\s*)?(?:experience|experiencia|exp)"
    match = re.search(pattern, jd_text, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return 3.0
