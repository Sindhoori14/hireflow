"""Fairness guardrails ensuring protected attributes are excluded from matching."""

PROTECTED_ATTRIBUTES: frozenset[str] = frozenset({
    "gender", "sex", "religion", "caste", "ethnicity", "race",
    "disability", "age", "date_of_birth", "dob", "marital_status",
    "nationality", "photo", "photograph", "pregnant", "veteran",
})


def strip_protected_fields(payload: dict) -> dict:
    """Return a copy of payload with any protected characteristic keys removed."""
    return {k: v for k, v in payload.items() if k.lower() not in PROTECTED_ATTRIBUTES}
