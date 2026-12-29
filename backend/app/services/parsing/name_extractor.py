"""Heuristic candidate name extraction from top resume lines."""

import re

IGNORE_HEADERS = {
    "resume",
    "curriculum vitae",
    "cv",
    "summary",
    "profile",
    "contact",
    "objective",
    "experience",
    "education",
    "skills",
}


def extract_candidate_name(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:6]:
        low = line.lower().strip(":|- ")
        if low in IGNORE_HEADERS:
            continue
        if "@" in line or "http" in low or "linkedin" in low or "github" in low:
            continue
        if re.search(r"\d{3}", line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z][A-Za-z.\'-]*$", w) for w in words):
            return " ".join(w if w.isupper() and len(w) <= 2 else w.capitalize() for w in words)
    return None
