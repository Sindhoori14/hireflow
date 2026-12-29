"""Employment history and total years of experience extraction."""

import re
from datetime import datetime

DATE_RANGE_RE = re.compile(
    r"(?P<start>(?:19|20)\d{2})\s*[-–to]+\s*(?P<end>(?:19|20)\d{2}|present|current)",
    re.IGNORECASE,
)
YEARS_MENTION_RE = re.compile(r"\b(\d+(?:\.\d+)?)\+?\s+years?\s+(?:of\s+)?experience\b", re.IGNORECASE)
ROLE_HINT_RE = re.compile(
    r"\b(engineer|developer|manager|analyst|architect|scientist|designer|lead|director|intern|specialist|consultant)\b",
    re.IGNORECASE,
)


def extract_experience(text: str) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for line in text.splitlines():
        cleaned = line.strip()
        if not cleaned or len(cleaned) > 220:
            continue
        date_match = DATE_RANGE_RE.search(cleaned)
        if date_match or (ROLE_HINT_RE.search(cleaned) and not cleaned.lower().startswith("summary")):
            entries.append(
                {
                    "raw": cleaned,
                    "start_year": date_match.group("start") if date_match else "",
                    "end_year": date_match.group("end") if date_match else "",
                }
            )
    return entries[:12]


def estimate_total_years(text: str, experience: list[dict[str, str]]) -> float:
    explicit = YEARS_MENTION_RE.findall(text)
    if explicit:
        return round(max(float(y) for y in explicit), 1)
    current_year = datetime.now().year
    ranges: list[tuple[int, int]] = []
    for entry in experience:
        s = entry.get("start_year")
        e = entry.get("end_year")
        if not s:
            continue
        start_y = int(s)
        end_y = current_year if (not e or e.lower() in {"present", "current"}) else int(e)
        if 1970 <= start_y <= end_y <= current_year + 1:
            ranges.append((start_y, end_y))
    if not ranges:
        return 0.0
    # Merge overlapping intervals
    ranges.sort()
    merged = [ranges[0]]
    for start_y, end_y in ranges[1:]:
        prev_s, prev_e = merged[-1]
        if start_y <= prev_e:
            merged[-1] = (prev_s, max(prev_e, end_y))
        else:
            merged.append((start_y, end_y))
    return float(sum(e - s for s, e in merged))
