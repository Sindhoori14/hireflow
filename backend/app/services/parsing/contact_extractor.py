"""Email and phone number extraction from resume text."""

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}")


def extract_contact_info(text: str) -> tuple[str | None, str | None]:
    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)
    email = email_match.group(0).lower() if email_match else None
    phone = re.sub(r"\s+", " ", phone_match.group(0).strip()) if phone_match else None
    return email, phone
