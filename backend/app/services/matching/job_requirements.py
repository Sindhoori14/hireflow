"""Structured job requirement extraction combining explicit JobSkill rows and JD text."""

import re
from dataclasses import dataclass, field

from app.services.matching.skill_normalizer import normalize_skills
from app.services.parsing.skill_extractor import extract_skills

MIN_YEARS_RE = re.compile(r"\b(\d+(?:\.\d+)?)\+?\s+years?\b", re.IGNORECASE)


@dataclass
class StructuredJobRequirements:
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    min_years_experience: float = 0.0
    combined_text: str = ""


def extract_job_requirements(
    title: str,
    description: str,
    requirements_text: str = "",
    explicit_required: list[str] | None = None,
    explicit_preferred: list[str] | None = None,
    min_years_experience: float = 0.0,
) -> StructuredJobRequirements:
    combined = f"{title}\n{description}\n{requirements_text}".strip()
    inferred_skills = extract_skills(combined)

    req = normalize_skills((explicit_required or []) + ([] if explicit_required else inferred_skills))
    pref = normalize_skills([s for s in (explicit_preferred or []) if s.strip().lower() not in set(req)])

    years = min_years_experience
    if years <= 0:
        matches = MIN_YEARS_RE.findall(combined)
        if matches:
            years = min(float(m) for m in matches)

    return StructuredJobRequirements(
        required_skills=req,
        preferred_skills=pref,
        min_years_experience=years,
        combined_text=combined,
    )
