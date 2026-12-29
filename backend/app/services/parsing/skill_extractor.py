"""Dictionary-backed technical and domain skill extraction."""

import re

KNOWN_SKILLS: list[str] = [
    "python", "java", "javascript", "typescript", "go", "rust", "c++", "c#", "sql", "r",
    "fastapi", "django", "flask", "spring boot", "node.js", "express", "react", "next.js", "vue", "angular",
    "tailwind css", "html", "css", "graphql", "rest api",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite",
    "docker", "kubernetes", "terraform", "aws", "gcp", "azure", "linux", "nginx", "ci/cd", "github actions",
    "git", "celery", "kafka", "rabbitmq",
    "machine learning", "deep learning", "nlp", "natural language processing", "scikit-learn",
    "pytorch", "tensorflow", "pandas", "numpy", "spacy", "sentence transformers", "llm", "rag",
    "pytest", "vitest", "playwright", "jest", "unit testing", "tdd",
    "agile", "scrum", "system design", "microservices", "data engineering", "etl", "airflow", "spark",
]


def extract_skills(text: str) -> list[str]:
    lower = text.lower()
    found: list[str] = []
    seen: set[str] = set()
    for skill in KNOWN_SKILLS:
        escaped = re.escape(skill)
        pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
        if re.search(pattern, lower) and skill not in seen:
            seen.add(skill)
            found.append(skill)
    return sorted(found)
