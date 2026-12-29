"""Component scoring functions for explainable AI candidate-job matching."""

from app.services.matching.embeddings import compute_semantic_similarity
from app.services.matching.skill_normalizer import normalize_skills


def score_semantic_fit(resume_text: str, job_text: str) -> tuple[float, str]:
    score, backend = compute_semantic_similarity(resume_text, job_text)
    return round(score * 100.0, 2), backend


def score_skill_coverage(
    candidate_skills: list[str],
    target_skills: list[str],
) -> tuple[float, list[str], list[str]]:
    cand_set = set(normalize_skills(candidate_skills))
    target_norm = normalize_skills(target_skills)
    if not target_norm:
        return 100.0, [], []
    matched = [s for s in target_norm if s in cand_set]
    missing = [s for s in target_norm if s not in cand_set]
    pct = round((len(matched) / len(target_norm)) * 100.0, 2)
    return pct, matched, missing


def score_experience_relevance(candidate_years: float, min_required_years: float) -> float:
    if min_required_years <= 0:
        return 100.0
    if candidate_years <= 0:
        return 0.0
    ratio = candidate_years / min_required_years
    if ratio >= 1.0:
        return 100.0
    return round(min(100.0, ratio * 100.0), 2)
