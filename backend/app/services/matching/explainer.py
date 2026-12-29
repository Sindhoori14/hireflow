"""Human-readable explanation builder for candidate-job match results."""


def build_match_explanation(
    *,
    overall_score: float,
    semantic_score: float,
    required_skill_score: float,
    preferred_skill_score: float,
    experience_score: float,
    matched_required: list[str],
    missing_required: list[str],
    matched_preferred: list[str],
    candidate_years: float,
    min_required_years: float,
    weights: dict[str, float],
    embedding_backend: str,
) -> tuple[str, list[str]]:
    parts = [
        f"Overall match score: {overall_score:.1f}/100 "
        f"(semantic {semantic_score:.1f} × {weights['semantic']:.2f}, "
        f"required skills {required_skill_score:.1f} × {weights['required_skills']:.2f}, "
        f"preferred skills {preferred_skill_score:.1f} × {weights['preferred_skills']:.2f}, "
        f"experience {experience_score:.1f} × {weights['experience']:.2f})."
    ]
    if matched_required:
        parts.append(f"Matched required skills ({len(matched_required)}): {', '.join(matched_required)}.")
    if missing_required:
        parts.append(f"Missing required skills ({len(missing_required)}): {', '.join(missing_required)}.")
    if matched_preferred:
        parts.append(f"Matched preferred skills: {', '.join(matched_preferred)}.")
    if min_required_years > 0:
        parts.append(
            f"Candidate shows {candidate_years:.1f} years of experience vs {min_required_years:.1f} years requested."
        )

    limitations = [
        f"Semantic similarity computed via '{embedding_backend}' backend.",
        "Automated matching is advisory only; recruiters must make all shortlisting and rejection decisions.",
        "Protected characteristics (gender, age, religion, ethnicity, disability, photos) are excluded.",
    ]
    if missing_required:
        limitations.append("Skills phrased using unlisted synonyms or implicit project descriptions may not be detected.")

    return " ".join(parts), limitations
