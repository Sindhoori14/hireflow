"""Unified resume parsing pipeline returning structured candidate information."""

from dataclasses import dataclass, field

from app.services.parsing.contact_extractor import extract_contact_info
from app.services.parsing.docx_extractor import extract_text_from_docx
from app.services.parsing.education_extractor import extract_education
from app.services.parsing.experience_extractor import extract_experience, estimate_total_years
from app.services.parsing.name_extractor import extract_candidate_name
from app.services.parsing.pdf_extractor import extract_text_from_pdf
from app.services.parsing.skill_extractor import extract_skills


@dataclass
class ParsedResumeData:
    raw_text: str
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = field(default_factory=list)
    education: list[dict[str, str]] = field(default_factory=list)
    experience: list[dict[str, str]] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    total_years_experience: float = 0.0
    confidence_score: float = 0.0
    warnings: list[str] = field(default_factory=list)


def _extract_projects(cleaned_text: str) -> list[str]:
    """Extract concise project headings under a Projects section without inventing details."""
    lines = [ln.strip() for ln in cleaned_text.splitlines()]
    projects: list[str] = []
    in_section = False
    stop_headers = {"experience", "education", "skills", "certifications", "summary", "awards"}
    for line in lines:
        low = line.lower().rstrip(":")
        if low in {"projects", "key projects", "selected projects"}:
            in_section = True
            continue
        if in_section:
            if not line:
                continue
            if low in stop_headers:
                break
            cleaned_item = line.lstrip("-*• ").strip()
            if 3 <= len(cleaned_item) <= 120:
                projects.append(cleaned_item)
            if len(projects) >= 8:
                break
    return projects


def extract_raw_text(data: bytes, extension: str) -> str:
    ext = extension.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(data)
    if ext == ".docx":
        return extract_text_from_docx(data)
    if ext == ".txt":
        return data.decode("utf-8", errors="ignore").strip()
    raise ValueError(f"Unsupported resume extension: {extension}")


def parse_resume_text(raw_text: str) -> ParsedResumeData:
    cleaned = raw_text.strip()
    warnings: list[str] = []
    if not cleaned:
        return ParsedResumeData(
            raw_text="",
            warnings=["No text content could be extracted from this document."],
        )

    name = extract_candidate_name(cleaned)
    email, phone = extract_contact_info(cleaned)
    skills = extract_skills(cleaned)
    education = extract_education(cleaned)
    experience = extract_experience(cleaned)
    projects = _extract_projects(cleaned)
    years = estimate_total_years(cleaned, experience)

    if not skills:
        warnings.append("No technical skills were automatically detected; review and add manually.")
    if not education:
        warnings.append("No education entries were detected.")
    if not experience:
        warnings.append("No work experience entries were detected.")

    signals = [
        1.0 if name else 0.0,
        1.0 if email else 0.0,
        1.0 if skills else 0.0,
        1.0 if education else 0.0,
        1.0 if experience else 0.0,
    ]
    confidence = round(sum(signals) / len(signals), 2)

    return ParsedResumeData(
        raw_text=cleaned,
        name=name,
        email=email,
        phone=phone,
        skills=skills,
        education=education,
        experience=experience,
        projects=projects,
        total_years_experience=years,
        confidence_score=confidence,
        warnings=warnings,
    )


def parse_resume_bytes(data: bytes, extension: str) -> ParsedResumeData:
    return parse_resume_text(extract_raw_text(data, extension))
