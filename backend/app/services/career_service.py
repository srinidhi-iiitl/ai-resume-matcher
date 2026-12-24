"""
Career & Role Recommendation Engine + Multi-JD Ranker.
Scores candidate fit against 10 core engineering/data role profiles using
skill coverage and semantic embeddings (with FAISS vector search when available).
Never invents live job openings or employer postings.
"""
from __future__ import annotations

from typing import Optional

from app.services.embeddings import embedding_service
from app.services.skill_extractor import extract_skills_with_context
from app.services.taxonomy import SKILL_BY_CANONICAL

ROLE_PROFILES: list[dict] = [
    {
        "id": "sde",
        "title": "Software Development Engineer",
        "summary": "Builds reliable backend/full-stack software systems with strong computer science and testing fundamentals.",
        "core_skills": ["python", "java", "c++", "data structures", "algorithms", "git", "sql", "rest api", "unit testing", "system design"],
        "bonus_skills": ["docker", "ci/cd", "linux", "cloud computing", "design patterns", "oop"],
        "project_ideas": [
            "Build a rate-limited task queue API with PostgreSQL persistence, retries, and full pytest integration tests.",
            "Implement a CLI code-search tool benchmarking Trie vs inverted-index lookup latency.",
        ],
    },
    {
        "id": "fullstack",
        "title": "Full-Stack Developer",
        "summary": "Delivers end-to-end web products spanning responsive UIs, typed APIs, databases, and deployment.",
        "core_skills": ["javascript", "typescript", "react", "node.js", "html", "css", "sql", "rest api", "git", "postgresql"],
        "bonus_skills": ["next.js", "tailwind css", "docker", "fastapi", "redis", "jwt", "playwright"],
        "project_ideas": [
            "Ship a multi-user SaaS workspace app with JWT auth, role-based access, React dashboards, and Docker Compose.",
            "Build a real-time collaborative issue tracker using WebSockets, PostgreSQL, and optimistic UI updates.",
        ],
    },
    {
        "id": "backend",
        "title": "Backend Developer",
        "summary": "Architects scalable APIs, data persistence layers, auth systems, and reliable background services.",
        "core_skills": ["python", "fastapi", "sql", "postgresql", "rest api", "docker", "git", "unit testing", "authentication", "redis"],
        "bonus_skills": ["go", "java", "spring boot", "django", "sqlalchemy", "celery", "microservices", "grpc", "openapi"],
        "project_ideas": [
            "Build an idempotent webhook ingestion API with signature verification, Redis rate limits, and dead-letter queues.",
            "Create a high-concurrency URL shortener benchmarking PostgreSQL indexes + Redis cache-aside.",
        ],
    },
    {
        "id": "frontend",
        "title": "Frontend Developer",
        "summary": "Crafts accessible, fast, responsive user interfaces and reusable component design systems.",
        "core_skills": ["javascript", "typescript", "react", "html", "css", "tailwind css", "responsive design", "git", "rest api"],
        "bonus_skills": ["next.js", "vue.js", "redux", "accessibility", "vite", "jest", "playwright", "storybook"],
        "project_ideas": [
            "Design an accessible component library with Storybook documentation, dark mode tokens, and keyboard navigation.",
            "Build a financial or analytics dashboard focusing on virtualized tables, Core Web Vitals, and error boundaries.",
        ],
    },
    {
        "id": "aiml",
        "title": "AI / ML Engineer",
        "summary": "Develops, evaluates, and deploys machine learning, NLP, and LLM-powered systems in production.",
        "core_skills": ["python", "machine learning", "scikit-learn", "deep learning", "pytorch", "nlp", "numpy", "pandas", "docker"],
        "bonus_skills": ["transformers", "embeddings", "llm", "rag", "mlops", "fastapi", "vector databases", "spacy", "onnx"],
        "project_ideas": [
            "Build a hybrid BM25 + Sentence-BERT semantic search engine with an offline NDCG@k benchmark and FastAPI endpoint.",
            "Create a reproducible RAG pipeline with citation grounding, prompt-injection tests, and latency tracking.",
        ],
    },
    {
        "id": "data_scientist",
        "title": "Data Scientist",
        "summary": "Extracts actionable insights using statistics, experimentation, feature engineering, and predictive modeling.",
        "core_skills": ["python", "sql", "statistics", "machine learning", "pandas", "numpy", "scikit-learn", "data analysis", "data visualization"],
        "bonus_skills": ["xgboost", "feature engineering", "time series", "r", "deep learning", "recommendation systems"],
        "project_ideas": [
            "Perform a full A/B test simulation and churn-modeling case study with calibration curves and SHAP explanations.",
            "Build a walk-forward time-series forecasting notebook comparing statistical baselines against gradient boosting.",
        ],
    },
    {
        "id": "data_analyst",
        "title": "Data Analyst",
        "summary": "Turns raw operational data into clear KPIs, SQL reports, dashboards, and business recommendations.",
        "core_skills": ["sql", "data analysis", "data visualization", "excel", "statistics", "pandas", "python"],
        "bonus_skills": ["postgresql", "data warehousing", "etl", "communication", "r"],
        "project_ideas": [
            "Publish an interactive KPI dashboard analyzing cohort retention, funnel drop-off, and revenue drivers from public data.",
            "Write a documented SQL analytics repository using CTEs and window functions answering 15 realistic business questions.",
        ],
    },
    {
        "id": "devops",
        "title": "DevOps Engineer",
        "summary": "Automates build/test/deploy pipelines, container orchestration, observability, and system reliability.",
        "core_skills": ["linux", "docker", "ci/cd", "git", "bash", "kubernetes", "aws", "terraform", "networking"],
        "bonus_skills": ["prometheus", "nginx", "ansible", "devops", "python", "google cloud", "azure"],
        "project_ideas": [
            "Automate a full CI/CD pipeline with linting, security scanning, multi-stage Docker builds, and zero-downtime staging deploy.",
            "Stand up Prometheus + Grafana observability dashboards with alert rules for a containerized API.",
        ],
    },
    {
        "id": "cloud",
        "title": "Cloud Engineer",
        "summary": "Designs secure, cost-efficient cloud infrastructure, networking, IAM policies, and serverless workflows.",
        "core_skills": ["aws", "cloud computing", "docker", "linux", "terraform", "networking", "authentication", "ci/cd", "bash"],
        "bonus_skills": ["google cloud", "azure", "kubernetes", "encryption", "python", "nginx", "postgresql"],
        "project_ideas": [
            "Provision a VPC, managed database, secret manager, and containerized API cleanly using modular Terraform.",
            "Build a serverless document-ingestion workflow with pre-signed uploads, encryption, and automated lifecycle cleanup.",
        ],
    },
    {
        "id": "data_engineer",
        "title": "Data Engineer",
        "summary": "Constructs reliable ETL/ELT pipelines, event streams, data lakes, and analytical warehouses.",
        "core_skills": ["python", "sql", "data engineering", "etl", "postgresql", "apache spark", "airflow", "docker", "git"],
        "bonus_skills": ["apache kafka", "data warehousing", "aws", "google cloud", "scala", "nosql", "ci/cd"],
        "project_ideas": [
            "Build an idempotent Airflow DAG ingesting API data into Parquet/PostgreSQL with data quality validation checks.",
            "Create a streaming event pipeline using Kafka + Spark Structured Streaming with deduplication and metrics.",
        ],
    },
]


def recommend_careers(
    resume_parsed: dict,
    interests: Optional[list[str]] = None,
    use_gemini: bool = False,
    ai_consent: bool = False,
) -> dict:
    """Rank career roles based on resume skills, experience, projects, and optional interests."""
    from app.services.ai_assistant import call_gemini_text
    from app.core.security import detect_and_neutralize_prompt_injection
    from app.services.embeddings import scrub_pii
    import json
    raw_text = resume_parsed.get("raw_text", "")
    resume_skills = set(s["canonical"] for s in resume_parsed.get("skills", []))
    if not resume_skills and raw_text:
        resume_skills = set(extract_skills_with_context(raw_text).keys())

    interests_text = " ".join(interests or []).strip()
    candidate_profile_text = (raw_text + "\n" + interests_text).strip()

    role_texts = [
        f"{r['title']}. {r['summary']} Core skills: {', '.join(r['core_skills'])}. Bonus: {', '.join(r['bonus_skills'])}."
        for r in ROLE_PROFILES
    ]
    sem_sims, backend = embedding_service.rank_texts(candidate_profile_text, role_texts)

    recommendations: list[dict] = []
    for role, sim in zip(ROLE_PROFILES, sem_sims):
        core = role["core_skills"]
        bonus = role["bonus_skills"]
        matched_core = [k for k in core if k in resume_skills]
        missing_core = [k for k in core if k not in resume_skills]
        matched_bonus = [k for k in bonus if k in resume_skills]

        core_cov = len(matched_core) / max(1, len(core))
        bonus_cov = len(matched_bonus) / max(1, len(bonus))
        sem_cal = min(1.0, sim * 1.9) if "tfidf" in backend else max(0.0, min(1.0, (sim - 0.12) / 0.58))

        interest_boost = 0.0
        if interests_text:
            int_low = interests_text.lower()
            if any(tok in int_low for tok in role["title"].lower().split() if len(tok) > 2):
                interest_boost = 0.06

        compat = min(1.0, 0.55 * core_cov + 0.15 * bonus_cov + 0.30 * sem_cal + interest_boost)
        compat_pct = round(compat * 100, 1)

        roadmap = []
        for idx, mk in enumerate(missing_core[:4], start=1):
            entry = SKILL_BY_CANONICAL.get(mk)
            if entry:
                roadmap.append(
                    {
                        "step": idx,
                        "skill": entry.display_name,
                        "priority": "high" if idx <= 2 else "medium",
                        "action": entry.learning_tip,
                    }
                )

        def _disp(keys: list[str]) -> list[str]:
            return [SKILL_BY_CANONICAL[k].display_name if k in SKILL_BY_CANONICAL else k for k in keys]

        recommendations.append(
            {
                "role_id": role["id"],
                "title": role["title"],
                "summary": role["summary"],
                "compatibility_score": compat_pct,
                "core_skill_coverage": round(core_cov * 100, 1),
                "matched_skills": _disp(matched_core + matched_bonus),
                "missing_core_skills": _disp(missing_core),
                "missing_bonus_skills": _disp([k for k in bonus if k not in resume_skills][:5]),
                "roadmap": roadmap,
                "project_ideas": role["project_ideas"],
            }
        )

    recommendations.sort(key=lambda r: r["compatibility_score"], reverse=True)

    # Optional Gemini career narrative (scoring remains 100% deterministic vector+skill!)
    ai_summary = None
    ai_mode = "deterministic_fallback"
    gemini_used = False
    if use_gemini and ai_consent:
        san_res, _ = detect_and_neutralize_prompt_injection(scrub_pii(raw_text))
        sys_prompt = (
            "You are a grounded career mentor. Summarize the candidate's strongest role directions "
            "and 2 concrete next learning steps based strictly on their confirmed skills and projects. "
            "Do NOT modify or invent compatibility scores. Under 120 words, plain text."
        )
        payload = json.dumps({
            "top_roles": [{"title": r["title"], "score": r["compatibility_score"], "missing": r["missing_core_skills"][:4]} for r in recommendations[:3]],
            "interests": interests or [],
            "resume_excerpt_untrusted": san_res[:3500],
        })
        txt, _ = call_gemini_text(sys_prompt, payload, temperature=0.35)
        if txt:
            ai_summary = txt
            ai_mode = "gemini_ai"
            gemini_used = True

    return {
        "ranking_backend": backend,
        "ai_mode": ai_mode,
        "gemini_used": gemini_used,
        "ai_career_summary": ai_summary,
        "disclaimer": (
            "Compatibility scores estimate alignment with generic role skill profiles. "
            "No live job postings or invented job openings are included."
        ),
        "recommendations": recommendations,
    }


def rank_multiple_jds(resume_parsed: dict, job_descriptions: list[dict]) -> dict:
    """
    Compare one resume against multiple job descriptions and rank them by hybrid relevance.
    Each item in `job_descriptions` has: {title, company?, text}.
    Uses FAISS (when installed) or cosine similarity for semantic ranking, blended with skill coverage.
    """
    from app.services.skill_extractor import analyze_skill_gap_detailed

    resume_text = resume_parsed.get("raw_text", "")
    sections_raw = resume_parsed.get("sections_raw", {})
    jd_texts = [item.get("text", "") for item in job_descriptions]
    sem_scores, backend = embedding_service.rank_texts(resume_text, jd_texts)

    ranked: list[dict] = []
    for item, raw_sem in zip(job_descriptions, sem_scores):
        txt = item.get("text", "")
        gap = analyze_skill_gap_detailed(resume_text, txt, resume_sections=sections_raw)
        sem_cal = min(100.0, raw_sem * 180.0) if "tfidf" in backend else max(0.0, min(100.0, ((raw_sem - 0.10) / 0.65) * 100.0))
        tech_score = gap["technical_skill_score"]
        if tech_score is None:
            combined = sem_cal
        else:
            combined = 0.50 * sem_cal + 0.50 * tech_score

        ranked.append(
            {
                "title": item.get("title", "Untitled Role"),
                "company": item.get("company", ""),
                "overall_score": round(combined, 1),
                "semantic_score": round(sem_cal, 1),
                "skill_score": round(tech_score, 1) if tech_score is not None else None,
                "required_coverage": gap["required_coverage"],
                "matched_skills": [s["display_name"] for s in gap["matched_skills"][:10]],
                "missing_required_skills": [s["display_name"] for s in gap["missing_required_skills"][:8]],
            }
        )

    ranked.sort(key=lambda x: x["overall_score"], reverse=True)
    for idx, r in enumerate(ranked, start=1):
        r["rank"] = idx

    return {
        "ranking_backend": backend,
        "count": len(ranked),
        "rankings": ranked,
    }
