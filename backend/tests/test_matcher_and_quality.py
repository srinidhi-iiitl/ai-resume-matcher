from app.services.jd_analyzer import analyze_job_description
from app.services.matcher import run_hybrid_match, validate_and_normalize_weights
from app.services.quality_checker import check_resume_quality
from app.services.resume_parser import parse_resume_text


STRONG_RESUME = """Aarav Nair
aarav@example.com
https://github.com/aarav

SUMMARY
Backend and AI engineer with 3 years of experience building Python APIs and NLP systems.

TECHNICAL SKILLS
Python, FastAPI, PostgreSQL, SQL, Docker, Git, Scikit-learn, NLP, Machine Learning, pytest, REST API, Redis

EXPERIENCE
Software Engineer | CloudNLP Labs | 2023 - Present
- Engineered FastAPI and PostgreSQL backend services handling 25,000 requests per day.
- Built NLP semantic search pipeline with Scikit-learn improving top-5 recall by 28%.
- Automated pytest suites and Docker CI/CD pipelines, cutting deployment time by 40%.

PROJECTS
Semantic Matcher
- Designed a hybrid TF-IDF and embedding matcher for technical document ranking.

EDUCATION
B.Tech in Computer Science | 2019 - 2023
"""

UNRELATED_RESUME = """Sam Lee
sam@example.com

SUMMARY
Retail store supervisor with inventory scheduling and customer service focus.

EXPERIENCE
Shift Supervisor | City Mart | 2021 - Present
- Worked on daily shift rosters and assisted customers at checkout.
- Responsible for store opening checks.
"""

BACKEND_AI_JD = """Senior Backend & AI Software Engineer
We need an engineer with 2-4 years of experience building Python APIs and NLP services.

Responsibilities:
- Design scalable REST APIs with FastAPI and PostgreSQL.
- Build semantic search and machine learning pipelines using NLP.
- Containerize services with Docker and maintain pytest coverage.

Required Qualifications:
- Strong proficiency in Python, SQL, PostgreSQL, FastAPI, REST API, Docker, Git.
- Experience with Machine Learning, NLP, and pytest.

Preferred:
- Bonus experience with Redis, Kubernetes, and AWS.
"""


def test_weights_normalize_to_one():
    w = validate_and_normalize_weights({"semantic_similarity": 0.6, "technical_skills": 0.6})
    assert abs(sum(w.values()) - 1.0) < 1e-6


def test_strong_resume_outscores_unrelated_resume():
    r_strong = parse_resume_text(STRONG_RESUME).to_dict()
    r_weak = parse_resume_text(UNRELATED_RESUME).to_dict()

    m_strong = run_hybrid_match(r_strong, BACKEND_AI_JD)
    m_weak = run_hybrid_match(r_weak, BACKEND_AI_JD)

    assert m_strong["overall_score"] > m_weak["overall_score"] + 25
    assert "disclaimer" in m_strong
    assert m_strong["breakdown"]["technical_skills"]["score"] > 70
    assert m_weak["breakdown"]["project_relevance"]["available"] is False  # Missing section transparently handled


def test_jd_analyzer_and_quality_checker():
    r_weak = parse_resume_text(UNRELATED_RESUME).to_dict()
    jd_a = analyze_job_description(BACKEND_AI_JD, resume_parsed=r_weak)
    assert jd_a["experience_years_min"] == 2.0
    assert jd_a["experience_years_max"] == 4.0
    assert len(jd_a["required_skills"]) >= 5
    assert len(jd_a["preferred_skills"]) >= 2

    qual = check_resume_quality(r_weak)
    categories = {i["category"] for i in qual["issues"]}
    assert "weak_action_verbs" in categories
    assert "missing_metrics" in categories
    assert "missing_section" in categories
