"""Canonical skill normalization dictionary (case-insensitive alias resolution)."""

SKILL_ALIASES: dict[str, str] = {
    "py": "python",
    "python3": "python",
    "js": "javascript",
    "ecmascript": "javascript",
    "ts": "typescript",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "nodejs": "node.js",
    "postgres": "postgresql",
    "psql": "postgresql",
    "k8s": "kubernetes",
    "gcp": "google cloud platform",
    "amazon web services": "aws",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "ml": "machine learning",
    "dl": "deep learning",
    "natural language processing": "nlp",
    "cicd": "ci/cd",
    "rest": "rest api",
    "restful api": "rest api",
    "tailwind": "tailwind css",
    "golang": "go",
}


def normalize_skill(skill: str) -> str:
    cleaned = " ".join(skill.strip().lower().split())
    return SKILL_ALIASES.get(cleaned, cleaned)


def normalize_skills(skills: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for s in skills:
        norm = normalize_skill(s)
        if norm and norm not in seen:
            seen.add(norm)
            result.append(norm)
    return sorted(result)
