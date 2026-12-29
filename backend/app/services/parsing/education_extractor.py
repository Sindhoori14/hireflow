"""Education history extraction from resume text."""

import re

DEGREE_RE = re.compile(
    r"\b(b\.?s\.?|b\.?sc\.?|b\.?tech\.?|b\.?e\.?|bachelor(?:'s)?|m\.?s\.?|m\.?sc\.?|m\.?tech\.?|master(?:'s)?|mba|ph\.?d\.?|doctorate)\b",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


def extract_education(text: str) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for line in text.splitlines():
        cleaned = line.strip()
        if not cleaned or len(cleaned) > 220:
            continue
        match = DEGREE_RE.search(cleaned)
        if match:
            key = cleaned.lower()
            if key in seen:
                continue
            seen.add(key)
            year_match = YEAR_RE.search(cleaned)
            results.append(
                {
                    "degree": match.group(0),
                    "raw": cleaned,
                    "year": year_match.group(0) if year_match else "",
                }
            )
    return results
