import io
import pytest
from docx import Document

from app.core.errors import FileValidationError
from app.services.resume_parser import parse_resume_bytes, parse_resume_text


SAMPLE_RESUME = """Jane Doe
jane.doe@example.com | +1 555-234-5678
San Francisco, CA
https://github.com/janedoe https://linkedin.com/in/janedoe

SUMMARY
Full-stack engineer focused on Python, React, and scalable APIs.

TECHNICAL SKILLS
Python, JavaScript, React, FastAPI, PostgreSQL, Docker, Git, C++

EXPERIENCE
Software Engineer | Beta Corp | 2022 - Present
- Built FastAPI microservices handling 50,000+ daily requests.
- Reduced query latency by 42% using PostgreSQL composite indexes.

PROJECTS
ResAi Studio
- Developed an NLP resume analysis pipeline using scikit-learn and spaCy.

EDUCATION
B.S. in Computer Science | 2018 - 2022 | GPA: 3.8/4.0

CERTIFICATIONS
AWS Certified Cloud Practitioner

ACHIEVEMENTS
Winner, Regional AI Hackathon 2023
"""


def test_parse_structured_text_resume():
    parsed = parse_resume_text(SAMPLE_RESUME)
    d = parsed.to_dict()
    assert d["contact"]["email"] == "jane.doe@example.com"
    assert d["contact"]["name"] == "Jane Doe"
    assert len(d["links"]) == 2
    assert len(d["experience"]) >= 1
    assert len(d["projects"]) >= 1
    assert len(d["education"]) >= 1
    assert len(d["certifications"]) >= 1
    assert len(d["achievements"]) >= 1
    assert d["estimated_years_experience"] >= 3.0
    assert d["confidence"]["contact"] > 0.7


def test_parse_docx_bytes():
    doc = Document()
    doc.add_paragraph("Alex Rivera")
    doc.add_paragraph("alex@example.com")
    doc.add_paragraph("TECHNICAL SKILLS")
    doc.add_paragraph("Python, SQL, Docker, pytest")
    doc.add_paragraph("EXPERIENCE")
    doc.add_paragraph("Backend Developer | 2023 - 2025")
    doc.add_paragraph("- Built REST API services in FastAPI.")
    buf = io.BytesIO()
    doc.save(buf)

    parsed = parse_resume_bytes(buf.getvalue(), ".docx")
    assert parsed.contact["email"] == "alex@example.com"
    assert any(s["canonical"] == "python" for s in parsed.skills)


def test_empty_and_malformed_pdf_rejected():
    with pytest.raises(FileValidationError):
        parse_resume_text("   ")

    with pytest.raises(FileValidationError):
        parse_resume_bytes(b"%PDF-1.4\nGARBAGE CORRUPT CONTENT", ".pdf")
