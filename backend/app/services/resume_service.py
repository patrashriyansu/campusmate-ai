"""Resume upload + analysis service.

Text extraction handles PDF (pypdf), DOCX (python-docx) and plain text.
Analysis is deterministic and runs offline: it extracts skills from a
target-role keyword set, scores ATS friendliness and flags improvements.
The LLM (when enabled) can generate a richer narrative summary.
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.models import Resume

ALLOWED_RESUME_TYPES = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "txt": "text/plain"}

# Role -> expected skills. Used to compute skills + missing skills.
ROLE_SKILLS: dict[str, list[str]] = {
    "software engineer": [
        "python", "java", "c++", "javascript", "sql", "git", "docker",
        "data structures", "algorithms", "rest api", "react", "node.js",
        "postgresql", "aws", "machine learning", "unit testing",
    ],
    "backend developer": [
        "python", "java", "go", "sql", "postgresql", "redis", "docker",
        "kubernetes", "rest api", "microservices", "aws", "git", "rabbitmq",
    ],
    "frontend developer": [
        "javascript", "typescript", "react", "vue", "html", "css", "tailwind",
        "redux", "next.js", "git", "rest api", "testing",
    ],
    "data scientist": [
        "python", "sql", "pandas", "numpy", "scikit-learn", "tensorflow",
        "pytorch", "matplotlib", "statistics", "machine learning", "deep learning",
        "tableau", "power bi",
    ],
    "data analyst": [
        "sql", "excel", "python", "pandas", "tableau", "power bi", "statistics",
        "sql server", "power query",
    ],
    "devops engineer": [
        "linux", "docker", "kubernetes", "aws", "terraform", "jenkins", "git",
        "ci/cd", "ansible", "python", "shell scripting", "monitoring",
    ],
    "ml engineer": [
        "python", "tensorflow", "pytorch", "docker", "mlops", "aws", "sql",
        "pandas", "numpy", "scikit-learn", "kubernetes",
    ],
}

GENERIC_SKILLS = [
    "communication", "teamwork", "problem solving", "leadership", "time management",
    "collaboration", "adaptability", "critical thinking",
]

ATS_KEYWORDS = [
    "experience", "project", "education", "skill", "achievement", "internship",
    "responsibilit", "certification", "gpa", "summary", "objective",
    "python", "java", "sql", "javascript", "git",
]


def extract_text(file_path: str, file_type: str) -> str:
    """Extract plain text from a PDF/DOCX/TXT file."""
    if file_type == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if file_type == "docx":
        import docx

        document = docx.Document(file_path)
        return "\n".join(p.text for p in document.paragraphs)
    if file_type == "txt":
        with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    raise ValueError(f"Unsupported resume file type: {file_type}")


def _canonical_skill_list() -> list[str]:
    skills: list[str] = []
    for group in ROLE_SKILLS.values():
        for s in group:
            if s not in skills:
                skills.append(s)
    return skills


def _normalize_role(target_role: str) -> str:
    role = target_role.lower().strip()
    for known, variants in {
        "software engineer": ["software engineer", "sde", "sw engineer", "software development engineer"],
        "backend developer": ["backend"],
        "frontend developer": ["frontend", "web developer"],
        "data scientist": ["data scientist"],
        "data analyst": ["data analyst"],
        "devops engineer": ["devops", "sre", "cloud engineer"],
        "ml engineer": ["ml engineer", "machine learning engineer"],
    }.items():
        if any(v in role for v in variants):
            return known
    return "software engineer"


def analyze_resume_text(text: str, target_role: str) -> dict:
    """Deterministic resume analysis. Returns summary, skills, missing, ats score."""
    lowered = text.lower()
    role = _normalize_role(target_role)
    expected = ROLE_SKILLS.get(role, ROLE_SKILLS["software engineer"])

    found_skills = [s for s in _canonical_skill_list() if s in lowered]
    missing = [s for s in expected if s not in found_skills]

    soft = [s for s in GENERIC_SKILLS if s in lowered]

    # ATS score (0-100) from heuristic signals.
    score = 40
    score += min(len(found_skills) * 3, 24)
    score += min(len(soft) * 2, 10)
    score += 8 if any(k in lowered for k in ["experience", "internship"]) else 0
    score += 6 if re.search(r"\bproject", lowered) else 0
    score += 6 if re.search(r"\beducation", lowered) or re.search(r"\bb\.?\s?t\.?e?c\b|\bbachelor", lowered) else 0
    score += 4 if re.search(r"\bgpa|cgpa|\d\.\d\d\b", lowered) else 0
    score += 2 if re.search(r"linkedin|github|portfolio", lowered) else 0
    score = min(score, 100)

    # Missing ATS sections.
    sections_missing = [s for s in ["Summary", "Projects", "Achievements", "Certifications"] if s.lower() not in lowered]

    # Rough experience / education extraction for the narrative.
    years = re.findall(r"(\d+)\s*\+?\s*(?:years?|yrs?)", lowered)

    summary = (
        f"Your resume targets a **{role.title()}** role. "
        f"We detected **{len(found_skills)}** relevant skills, including "
        f"{', '.join(found_skills[:5]) or 'none detected'}. "
    )
    if len(found_skills) < 6:
        summary += "There's room to add more role-specific keywords. "
    if missing:
        summary += f"Consider highlighting: {', '.join(missing[:6])}."
    if years:
        summary += f" {years[0]} years of experience detected."

    return {
        "target_role": role,
        "summary": summary,
        "skills": found_skills,
        "missing_skills": missing[:10],
        "soft_skills": soft,
        "ats_score": score,
        "sections_missing": sections_missing,
        "years_experience": years[:1],
        "suggestions": [
            "Use a standard section order: Summary, Skills, Experience, Projects, Education.",
            f"Add missing ATS keywords for {role}: " + (", ".join(missing[:6]) or "none"),
            "Quantify impact with numbers (e.g. 'reduced load time by 40%').",
            "Include links to GitHub/LinkedIn/portfolio.",
            "Tailor the resume summary to the exact job description.",
        ],
    }


def save_analysis(
    db: Session,
    *,
    user_id: int,
    filename: str,
    file_type: str,
    file_path: str,
    extracted_text: str,
    analysis: dict,
) -> Resume:
    resume = Resume(
        user_id=user_id,
        filename=filename,
        file_type=file_type,
        file_path=file_path,
        extracted_text=extracted_text[:50000],
        summary=analysis.get("summary", ""),
        skills=analysis.get("skills", []),
        missing_skills=analysis.get("missing_skills", []),
        ats_score=analysis.get("ats_score", 0),
        analysis=analysis,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def latest_resume(db: Session, user_id: int) -> Resume | None:
    return (
        db.query(Resume)
        .filter(Resume.user_id == user_id)
        .order_by(Resume.created_at.desc())
        .first()
    )
