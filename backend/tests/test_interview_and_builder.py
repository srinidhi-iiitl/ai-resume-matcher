from app.services.matcher import calibrate_cosine_similarity, run_hybrid_match
from app.services.interview_service import evaluate_interview_answer
from app.services.resume_parser import parse_resume_text

DOCKER_Q = "How do you design a secure, small, fast-building Dockerfile for a Python or Node.js production service?"
DOCKER_REF = (
    "Use multi-stage builds, pinned slim base images, layer caching for dependency files, "
    "non-root USER, healthchecks, and no secrets baked into layers."
)
DOCKER_CONCEPTS = ["Multi-stage builds", "Least privilege"]


def test_interview_evaluator_unrelated_answer_gets_low_score():
    unrelated = (
        "First, I compare hash sets in O(n+m) time because nested loops scale poorly. "
        "For example, matching 200 skills stays linear and handles duplicates cleanly. "
        "Therefore a dictionary gives constant-time average lookup."
    )
    ev = evaluate_interview_answer(DOCKER_Q, unrelated, DOCKER_REF, DOCKER_CONCEPTS)
    assert ev["on_topic"] is False
    assert ev["score"] <= 2.5
    assert "Off-Topic" in ev["rating"]


def test_interview_evaluator_correct_answer_scores_high():
    correct = (
        "To build a secure and small Dockerfile, I use multi-stage builds so compilers stay out of the final image. "
        "I pin slim base images, copy dependency manifests first for layer caching, run as a non-root user for least privilege, "
        "add healthchecks, and never bake secrets into image layers."
    )
    ev = evaluate_interview_answer(DOCKER_Q, correct, DOCKER_REF, DOCKER_CONCEPTS)
    assert ev["on_topic"] is True
    assert ev["score"] >= 6.5
    assert len(ev["concepts_covered"]) >= 1


def test_interview_evaluator_partial_answer_mid_score():
    partial = (
        "I prefer slim base images and copying requirements first so Docker layer caching avoids reinstalling packages. "
        "That keeps builds faster and images smaller in production."
    )
    ev = evaluate_interview_answer(DOCKER_Q, partial, DOCKER_REF, DOCKER_CONCEPTS)
    assert ev["on_topic"] is True
    assert 2.0 <= ev["score"] <= 7.5


def test_interview_evaluator_incorrect_answer_low():
    incorrect = (
        "For better performance I always copy the entire root directory as root user with latest tags "
        "and store API keys directly in ENV instructions inside the single large Ubuntu Dockerfile."
    )
    ev = evaluate_interview_answer(DOCKER_Q, incorrect, DOCKER_REF, DOCKER_CONCEPTS)
    assert ev["score"] < 6.0


def test_interview_evaluator_empty_and_keyword_stuffed():
    empty_ev = evaluate_interview_answer(DOCKER_Q, "", DOCKER_REF, DOCKER_CONCEPTS)
    assert empty_ev["score"] <= 1.0
    assert empty_ev["on_topic"] is False

    stuffed = "docker, dockerfile, image, container, layer, cache, root, slim, build, secrets, healthcheck, docker, docker, docker, image, image"
    stuffed_ev = evaluate_interview_answer(DOCKER_Q, stuffed, DOCKER_REF, DOCKER_CONCEPTS)
    assert stuffed_ev["score"] <= 4.0
    assert stuffed_ev["evaluation_breakdown"]["stuffing_penalty"] > 0


def test_semantic_calibration_no_artificial_inflation():
    # Previously 0.727 inflated to 96.5; empirically calibrated range [0.14, 0.87] gives 80.4
    cal_727 = calibrate_cosine_similarity(0.727, "all-MiniLM-L6-v2")
    assert 78.0 <= cal_727 <= 83.0
    assert calibrate_cosine_similarity(0.14, "all-MiniLM-L6-v2") == 0.0
    assert calibrate_cosine_similarity(0.87, "all-MiniLM-L6-v2") == 100.0


def test_pii_excluded_from_requirement_evidence():
    resume_text = (
        "Secret Name\nprivate.email@example.com | +91-9876543210\n"
        "https://github.com/privateuser\n\n"
        "EXPERIENCE\nBackend Engineer | Acme | 2023 - Present\n"
        "- Engineered FastAPI REST APIs with PostgreSQL and Docker serving production traffic.\n"
        "- Automated pytest integration tests in CI/CD pipelines."
    )
    jd = "Responsibilities:\n- Design FastAPI REST APIs with PostgreSQL and Docker.\n- Maintain pytest suites."
    parsed = parse_resume_text(resume_text).to_dict()
    res = run_hybrid_match(parsed, jd)
    for rm in res["requirement_matches"]:
        ev = rm.get("best_resume_evidence", "")
        assert "private.email@example.com" not in ev
        assert "9876543210" not in ev
        assert "github.com/privateuser" not in ev
        assert rm.get("evidence_status") in ("confirmed", "inferred", "uncertain", "missing")


def test_builder_exports_save_reanalyze_and_chat_endpoints(client):
    sample_resume = {
        "contact": {"name": "Taylor Builder", "email": "taylor@example.com", "phone": "+1 555-0100", "location": "Remote"},
        "links": [{"type": "github", "url": "https://github.com/taylor"}],
        "summary": "Backend engineer specializing in Python and FastAPI.",
        "skills": [{"display_name": "Python"}, {"display_name": "FastAPI"}, {"display_name": "PostgreSQL"}],
        "experience": [{"title": "Software Engineer | Demo", "date_range": "2023 - Present", "bullets": ["Built FastAPI services with PostgreSQL."]}],
        "projects": [{"title": "API Starter", "bullets": ["Dockerized REST API with pytest checks."]}],
        "education": [{"details": "B.S. Computer Science", "date_range": "2019 - 2023"}],
        "certifications": [],
        "achievements": [],
    }
    jd = "Required: Python, FastAPI, PostgreSQL, Docker, Kubernetes, pytest. Preferred: Redis."

    pdf_res = client.post("/api/resumes/export/pdf", json={"resume": sample_resume, "template": "modern"})
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    docx_res = client.post("/api/resumes/export/docx", json={"resume": sample_resume, "template": "classic"})
    assert docx_res.status_code == 200
    assert docx_res.content.startswith(b"PK\x03\x04")

    saved = client.post("/api/resumes/save-and-reanalyze", json={
        "resume": sample_resume,
        "label": "Builder Test v1",
        "job_description": jd,
        "job_title": "Backend Engineer",
    })
    assert saved.status_code == 201
    aid = saved.json()["analysis_id"]
    assert aid is not None

    chat_res = client.post("/api/assistant/chat", json={
        "analysis_id": aid,
        "question": "Why is my resume score low and which skills should I learn first?",
    })
    assert chat_res.status_code == 200
    data = chat_res.json()
    assert data["mode"] == "deterministic_fallback"
    assert len(data["confirmed_facts"]) >= 1
    assert len(data["suggestions"]) >= 1
