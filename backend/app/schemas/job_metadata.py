"""Structured metadata constants and validators for job descriptions."""

JOB_CATEGORIES: list[str] = [
    "Engineering",
    "Data & AI",
    "Product",
    "Design",
    "Security",
    "DevOps & SRE",
    "Operations",
    "Sales",
    "Marketing",
    "Human Resources",
    "Finance",
    "Legal",
]

EMPLOYMENT_TYPES: list[dict[str, str]] = [
    {"value": "full_time", "label": "Full-time"},
    {"value": "part_time", "label": "Part-time"},
    {"value": "contract", "label": "Contract"},
    {"value": "internship", "label": "Internship"},
    {"value": "temporary", "label": "Temporary"},
]

EXPERIENCE_LEVELS: list[dict[str, str]] = [
    {"value": "entry", "label": "Entry Level (0–2 yrs)"},
    {"value": "mid", "label": "Mid Level (2–5 yrs)"},
    {"value": "senior", "label": "Senior (5–8 yrs)"},
    {"value": "lead", "label": "Lead / Staff (8+ yrs)"},
    {"value": "executive", "label": "Executive"},
]
