# ResAi 2.0 — AI-Powered Career Intelligence Platform

**Analyze Smarter. Improve Faster. Build Your Career.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Sentence-BERT](https://img.shields.io/badge/Sentence--BERT-NLP-purple?style=for-the-badge)
![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-orange?style=for-the-badge)
![Gemini AI](https://img.shields.io/badge/Gemini-Generative_AI-4285F4?style=for-the-badge)

---

## Overview

ResAi 2.0 is an AI-powered career intelligence platform that combines semantic NLP, machine learning, vector search, and generative AI to deliver explainable resume analysis, personalized career recommendations, and intelligent job discovery.

Originally developed as a Flask-based TF-IDF resume matcher, ResAi has evolved into a full-stack AI application featuring:

- Hybrid semantic matching using Sentence-BERT, TF-IDF, and FAISS.
- Explainable resume-to-job compatibility scoring.
- Context-aware skill extraction and gap analysis.
- Gemini-powered resume optimization and interview evaluation.
- Real-time job discovery with personalized resume-based ranking.
- Secure authentication, privacy controls, and user-specific dashboards.
- Reproducible model evaluation and automated testing.

The original ResAi v1 Flask application is preserved at the repository root for backward compatibility and baseline comparison.

The upgraded ResAi 2.0 implementation is available on the `main` branch.

> **Disclaimer:** ResAi generates estimated resume-to-job relevance and ATS-style compatibility scores. These are not actual employer ATS scores, hiring probabilities, or guarantees of interview selection.
---

## Performance Highlights

| Evaluation Metric | Result |
|---|---:|
| NDCG@3 | 0.9664 |
| Mean Reciprocal Rank (MRR) | 1.0000 |
| Skill Extraction Precision | 98.65% |
| Skill Extraction Recall | 87.95% |
| Skill Extraction F1-score | 92.99% |
| Embedding Cache Hit Rate | 85.3% |
| Held-out Evaluation Dataset | 32 resume-job pairs |
| Semantic Calibration Dataset | 12 pairs |

### Improvements Over ResAi v1

- Improved skill extraction F1-score from **48.21% to 92.99%**.
- Improved skill extraction recall from **32.53% to 87.95%**.
- Reduced hard-negative recruiter relevance scores from **42.0% to 31.4%** after context-aware filtering.
- Achieved an **85.3% embedding cache hit rate** during benchmark evaluation.

> Results are measured on a small synthetic evaluation dataset. They demonstrate controlled benchmark performance and should not be interpreted as real-world hiring accuracy.

Detailed experimental results, calibration methodology, and error analysis are provided in the Benchmark Results section below.

---

## Table of Contents

- [Key Features](#key-features)
- [Architecture](#architecture)
- [Folder Structure](#folder-structure)
- [Benchmark Results](#benchmark-results-actual-measured-output)
- [Local Setup](#local-setup)
- [API Endpoints](#api-endpoints-overview)
- [Environment Variables](#environment-variables)
- [Screenshots](#screenshots-captured-from-live-running-app)
- [Running Tests](#running-tests)
- [Security and Responsible AI](#security-and-responsible-ai)
- [Deployment](#deployment--operational-considerations)
- [Known Limitations](#known-limitations)
- [Author](#author)

---

## Key Features

### Hybrid NLP & Explainable Matching Engine
- **Sentence-BERT (`all-MiniLM-L6-v2`)** dense embeddings with LRU SHA-256 caching and lazy loading on CPU.
- **Section-based chunking** so long resumes and job descriptions are never silently truncated.
- **TF-IDF n-gram + direct keyword similarity** combined with dense semantic signals.
- **Requirement-level semantic alignment** with optional **Cross-Encoder reranking** (`cross-encoder/ms-marco-MiniLM-L-6-v2`, configurable).
- **Configurable 6-factor scoring weights** (default: Semantic 30%, Technical Skills 30%, Experience 15%, Projects 10%, Keywords 10%, Structure 5%). Missing sections are marked unavailable and remaining weights are renormalized transparently.
- **Per-score explanations & evidence** from both the resume and job description.

### Context-Aware Skill Taxonomy & Gap Analysis
- **163 canonical skills** and **566 normalized aliases/lookup terms** across **17 domains** (Programming Languages, Frontend, Backend, Databases, AI/ML, Deep Learning, NLP, Generative AI, Cloud, DevOps, Cybersecurity, Data Engineering, Distributed Systems, Software Engineering, Testing, DSA, Soft Skills).
- **Fixed lookaround regex boundaries** so special-character skills like `C++`, `C#`, `.NET`, `Node.js`, and `Next.js` match accurately without false positives (e.g., `Java` inside `JavaScript`).
- **Required vs. Preferred** classification using JD headings and inline cues.
- **Negation detection** to avoid treating `"no experience with Kubernetes"` as confirmed experience.
- **Transferable / related skills** surfaced explicitly **without** counting them as confirmed matches.

### Structured Resume Parser & Job Description Analyzer
- Supports **PDF** (multi-page + two-column gutter heuristic), **DOCX** (paragraphs + tables), **TXT** (UTF-8 / Latin-1), and optional **OCR** hook for scanned PDFs (`ENABLE_OCR=true` with Tesseract).
- Extracts contact info, links, summary, skills, work experience, internships, projects, education, certifications, and achievements with per-section **confidence** and **source evidence**.
- JD analyzer extracts required/preferred skills, years of experience, education, certifications, responsibilities, seniority, role category, top keywords, and a plain-language summary.

### Generative AI Assistant, Interview Prep, Career Engine & Reports
- **AI Resume Optimizer**: Gemini API integration (consent-gated, prompt-injection hardened, timeout/retry protected) plus a rich deterministic fallback. Side-by-side original vs. suggested text with copy, accept, reject, and inline edit controls. Never fabricates experience or metrics — inserts bracketed placeholders where facts are missing.
- **Resume Quality Checker**: Detects missing sections, weak action verbs, long bullets, repetitive phrasing, missing measurable metrics, keyword stuffing, unclear project descriptions, parsing risks, and length vs. experience.
- **Interview Prep**: Personalized technical, DSA, project, system design, behavioral, HR, and missing-skill questions across 3 difficulty levels with interactive mock answer evaluation and session progress.
- **Career Recommendations & Multi-JD Ranker**: Compatibility scoring across 10 engineering/data roles with roadmaps and project ideas, plus multi-JD ranking using **FAISS** (`IndexFlatIP`) vector search.
- **Cover Letter Generator**: Grounded drafts in `professional`, `concise`, or `enthusiastic` tones.
- **Resume Version Comparison & History**: Side-by-side version deltas, Recharts visualizations, saved analyses, and **ReportLab PDF report exports**.
- **Auth, Onboarding, Guest Mode & Privacy**: Dedicated `/login` and `/register` pages with automatic sign-in into a lightweight skippable `/onboarding` flow (`onboarding_completed`, `onboarding_skipped`, and optional `career_preferences` pre-filling Job Discovery). Returning users go straight to `/dashboard`. Explicit Gemini AI consent is disabled by default and authoritatively enforced on the backend for authenticated users. Profile & Privacy includes display-name editing, password changes, JSON personal data export (`GET /api/auth/export`), and password-reauthenticated permanent account deletion (`DELETE /api/auth/data`). Instant guest mode remains available without sign-up.

---
## Architecture

```mermaid
flowchart TD
    U[User] --> F[React + TypeScript Frontend]
    F --> B[FastAPI Backend]

    B --> A[Authentication and Privacy]
    B --> P[Resume Parser]
    B --> J[Job Description Analyzer]
    B --> G[Generative AI Services]
    B --> L[Live Job Discovery]

    P --> N[Hybrid NLP Matching Engine]
    J --> N

    N --> S[Sentence-BERT Embeddings]
    N --> T[TF-IDF and Keyword Matching]
    N --> K[Context-Aware Skill Extraction]
    N --> E[Explainable Scoring]

    S --> V[FAISS Vector Search]
    L --> V
    L --> R[JSearch API]

    G --> M[Google Gemini AI]
    G --> H[Deterministic Fallback]

    B --> D[(PostgreSQL Database)]

    subgraph Infrastructure
        C[Docker Compose]
        CI[GitHub Actions CI]
    end
```

### Architecture Highlights

- Modular service-oriented backend built with FastAPI.
- Hybrid NLP pipeline combining dense embeddings and lexical similarity.
- FAISS-powered vector retrieval and personalized ranking.
- Consent-gated generative AI with deterministic fallback.
- PostgreSQL persistence with SQLAlchemy and Alembic migrations.
- Containerized application using Docker Compose.
- Automated backend testing and frontend build validation through GitHub Actions.

---

## Folder Structure

```text
ai-resume-matcher/
├── app.py, matcher.py, resume_parser.py, skills.py, templates/   # Preserved v1 Flask app
├── backend/
│   ├── app/
│   │   ├── main.py                      # FastAPI app, middleware, OpenAPI docs
│   │   ├── core/                        # Config, JWT/bcrypt, magic-byte checks, prompt-injection guard, logging, rate limit
│   │   ├── db/                          # SQLAlchemy models & session management
│   │   ├── schemas/                     # Pydantic v2 request/response contracts
│   │   ├── services/                    # Taxonomy, skill extractor, parser, JD analyzer, embeddings, matcher, quality, AI, interview, career, cover letter, PDF
│   │   └── api/routes/                  # REST routes (health, auth, analyze, resumes, assistant, interview, career, reports)
│   ├── alembic/                         # Alembic migrations (0001_initial_schema, 0002_user_onboarding, 0003_jwt_invalidation)
│   ├── tests/                           # Pytest suite + reproducible Playwright E2E scripts (e2e_onboarding_docker.py)
│   ├── benchmark/                       # Synthetic benchmark dataset & v1 vs v2 evaluator
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/                  # Layout (grouped collapsible sidebar + avatar menu), ConfirmModal, Logo, ScoreRing, SkillBadge, EmptyState
│   │   ├── context/                     # AuthContext, ToastContext, ThemeContext, AnalysisContext (auto-clears on logout)
│   │   ├── lib/                         # Typed API client & TypeScript types
│   │   └── pages/                       # Landing, Auth (Login/Register), Onboarding, Dashboard, Analyze, SkillGap, Optimizer, Editor, Assistant, Interview, Career, Jobs, CoverLetter, Compare, History, Profile, Settings
│   ├── package.json
│   ├── nginx.conf
│   └── Dockerfile
├── .github/workflows/ci.yml             # Backend pytest + frontend build CI
├── docker-compose.yml                   # PostgreSQL + Backend + Nginx Frontend
├── .env.example
└── README.md
```

---

## Benchmark Results (Actual Measured Output)

Two reproducible benchmarks are included:
- `python backend/benchmark/evaluate.py` — quick 3×5 synthetic suite.
- `python backend/benchmark/evaluate_expanded.py` — **strict calibration/evaluation split**: 12 calibration pairs used solely to derive `all-MiniLM-L6-v2` empirical cosine bounds (`[0.14, 0.87]`), evaluated on a held-out set of **4 JDs × 8 resumes (32 pairs)** including hard negatives, unrelated roles, paraphrased requirements, missing skills, and contradictory alias/negation evidence.

**Held-out Evaluation Results (32 pairs, real `all-MiniLM-L6-v2` on CPU):**

| Metric | v1 TF-IDF Baseline | v2 Hybrid Engine (`all-MiniLM-L6-v2`) |
| --- | --- | --- |
| NDCG@3 | `0.9664` | `0.9664` *(improved from `0.9108` after recruiter-context fix)* |
| MRR | `1.0000` | `1.0000` |
| Skill Extraction Precision | `0.9310` | `0.9865` |
| Skill Extraction Recall | `0.3253` | `0.8795` |
| Skill Extraction F1 | `0.4821` (TP 27, FP 2, FN 56) | `0.9299` (TP 73, FP 1, FN 10) |
| Observed Latency (steady-state CPU) | `2.08 ms / pair` | `49.58–680.48 ms / pair` *(varies with CPU load/cache)* |
| Embedding Cache Hits / Misses | N/A | `343 hits / 59 misses` (85.3% hit rate) |
| Mean Score — Strong Match | — | `81.5%` |
| Mean Score — Hard-Negative Recruiter | — | **`31.4%`** *(down from `42.0%` after recruiter-context fix)* |
| Mean Score — Unrelated Chef | — | `9.4%` |

*Honest error analysis:* Adding context-aware filtering for recruiting/screening (`"Screened resumes mentioning..."`) and learning-in-progress phrasing raised held-out `NDCG@3` from `0.9108` → **`0.9664`** and dropped the hard-negative recruiter mean score from `42.0%` → **`31.4%`**. The static ground-truth `skills_gt` in `expanded_dataset.py` was deliberately left unchanged (no benchmark manipulation), so the 8 excluded recruiter-screened buzzwords appear as FN in the raw skill table.

**Live Gemini AI (`google-genai` SDK, `v1beta`, `gemini-3.5-flash`):** Verified live across all 7 AI features (Optimizer, AI Assistant Chat, Interview Generation, Interview Off-Topic Evaluation, Cover Letter, Career Recommendations summary, and explicit Consent Gate fallback).

**Real Job Discovery (`/jobs`):** Verified live using **RapidAPI JSearch `/search-v2`** (`data.jobs` + `data.cursor` envelope) with 15-minute TTL caching, deduplication, real company logos, employment types, posting dates, conditional salary display, external application links, filters (location, country, work mode, employment type, posted date, experience), and **Sentence-BERT + FAISS resume-based ranking**. Optional **Adzuna** (`ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `ADZUNA_COUNTRY=in`) is also supported. Never fabricates postings, salaries, or URLs.

**Empirical Semantic Calibration (`CALIBRATION_PAIRS`, 12 pairs):**
- Label 0 (unrelated): mean cosine `0.140` (`0.119–0.179`)
- Label 1 (weak/adjacent): mean cosine `0.154` (`0.054–0.299`)
- Label 2 (good/paraphrased): mean cosine `0.555` (`0.479–0.665`)
- Label 3 (strong/direct): mean cosine `0.870` (`0.842–0.920`)
- Formula: `clamp((cos - 0.14) / (0.87 - 0.14), 0, 1) × 100` (so raw `0.727` maps to **`80.4/100`**, not the previously inflated `96.5/100`).

**Special-character, alias & contradictory-negation audit**
Input: `"Skills: C++, C#, .NET, Node.js, JS, ML, k8s. No experience with Kubernetes."`
- **v1 extracted:** `["node.js"]`
- **v2 confirmed:** `[".net", "c#", "c++", "javascript", "machine learning", "node.js"]`
- **v2 negated / contradictory (excluded from matches):** `[{"skill": "kubernetes", "contradictory": true, "terms": ["Kubernetes", "k8s"]}]`

When a skill is explicitly denied anywhere in a resume (even if an alias like `k8s` appears positively elsewhere), ResAi 2.0 conservatively excludes it from confirmed skills and surfaces both the denied and mentioned snippets transparently in the UI.

---

## Local Setup

### 1. Backend (FastAPI)

```bash
cd backend
python -m pip install -r requirements.txt
# Optional faster CPU PyTorch install:
# python -m pip install --extra-index-url https://download.pytorch.org/whl/cpu torch sentence-transformers faiss-cpu

# Run Alembic migrations (SQLite default, or set DATABASE_URL for PostgreSQL)
python -m alembic upgrade head

# Start API server (docs at http://127.0.0.1:8000/api/docs)
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### 3. Docker Compose (PostgreSQL + Backend + Frontend)

```bash
cp .env.example .env
# Edit SECRET_KEY (and optional GEMINI_API_KEY)
docker compose up --build
# Frontend: http://localhost:8080 | API docs: http://localhost:8000/api/docs
```

### 4. Original v1 Flask App (Preserved)

```bash
python app.py
# Open http://127.0.0.1:5000
```

---

## API Endpoints Overview

Interactive OpenAPI docs are served at `/api/docs`.

| Group | Endpoints |
| --- | --- |
| Health & Meta | `GET /api/health`, `GET /api/health/ready`, `GET /api/meta/taxonomy` |
| Auth & Privacy | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout` (JTI revocation), `GET /api/auth/me`, `POST /api/auth/onboarding`, `PATCH /api/auth/settings`, `POST /api/auth/change-password` (increments `token_version`), `GET /api/auth/export`, `DELETE /api/auth/data` (password reauth required) |
| Analysis | `POST /api/analyze` (multipart file), `POST /api/analyze/text`, `POST /api/analyze/multi-jd`, `GET /api/analyses`, `GET/DELETE /api/analyses/{id}` |
| Resumes & JDs | `GET /api/resumes`, `POST /api/resumes/upload`, `POST /api/resumes/compare`, `DELETE /api/resumes/{id}`, `GET/POST /api/jds` |
| AI Assistant | `POST /api/assistant/optimize`, `POST /api/assistant/cover-letter`, `GET /api/assistant/cover-letters` |
| Interview Prep | `POST /api/interview/generate`, `POST /api/interview/evaluate`, `GET /api/interview/sessions` |
| Career | `GET /api/career/roles`, `POST /api/career/recommendations` |
| PDF Reports | `GET /api/reports/{analysis_id}/pdf` |

---

## Environment Variables

See [`.env.example`](.env.example) for the complete list. Key variables:

| Variable | Default | Notes |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./resai_v2.db` | Use `postgresql://...` in production/Docker |
| `SECRET_KEY` | dev placeholder | **Required**: long random string in production |
| `CORS_ORIGINS` | `localhost:5173,localhost:3000` | Comma-separated allowed origins |
| `ENABLE_SENTENCE_TRANSFORMERS` | `true` | Falls back cleanly to TF-IDF if disabled/unavailable |
| `EMBEDDING_MODEL_NAME` | `all-MiniLM-L6-v2` | Lightweight CPU-friendly model (~80 MB) |
| `ENABLE_CROSS_ENCODER` | `false` | Optional higher-precision reranker (slower on CPU) |
| `ENABLE_OCR` | `false` | Requires Tesseract binary + `pytesseract` |
| `GEMINI_API_KEY` | *(empty)* | Optional; runs deterministic fallback when unset |

---

## Screenshots (Captured from Live Running App)

| Landing Page | Dashboard (Light Mode) |
| --- | --- |
| ![Landing Page](docs/screenshots/01_landing.png) | ![Dashboard Light](docs/screenshots/03_dashboard.png) |

| Dashboard (Dark Mode) | Resume Analysis & Explainable Scoring |
| --- | --- |
| ![Dashboard Dark](docs/screenshots/09_dashboard_dark.png) | ![Analyze Resume](docs/screenshots/02_analyze.png) |

| Skill-Gap Analysis | AI Resume Optimizer |
| --- | --- |
| ![Skill Gap](docs/screenshots/04_skill_gap.png) | ![AI Optimizer](docs/screenshots/05_optimizer.png) |

| Interview Preparation | Career Recommendations (MiniLM + FAISS) |
| --- | --- |
| ![Interview Prep](docs/screenshots/06_interview.png) | ![Career Recommendations](docs/screenshots/07_career.png) |

| AI Resume Editor & Builder (Live A4 + PDF/DOCX) | Grounded Resume AI Assistant |
| --- | --- |
| ![Resume Editor](docs/screenshots/11_resume_editor.png) | ![AI Assistant](docs/screenshots/12_ai_assistant.png) |

| Resume Version Comparison | Real Job Discovery (JSearch `/search-v2` + FAISS) |
| --- | --- |
| ![Compare Versions](docs/screenshots/08_compare.png) | ![Job Discovery](docs/screenshots/13_job_discovery.png) |

| Mobile Responsive View (390×844) |
| --- |
| ![Mobile Dashboard](docs/screenshots/10_mobile_dashboard.png) |

### Onboarding, Personalized Dashboard & Account Privacy

| Create Account (`/register`) | Personalized Onboarding (`/onboarding`) |
| --- | --- |
| ![Create Account](docs/screenshots/14_register_desktop.png) | ![Onboarding Desktop](docs/screenshots/15_onboarding_desktop.png) |

| New-User Dashboard (Empty State, No Fake Data) | Returning-User Dashboard (Light Mode) |
| --- | --- |
| ![Dashboard Empty](docs/screenshots/16_dashboard_empty_desktop.png) | ![Dashboard Populated](docs/screenshots/17_dashboard_populated_desktop.png) |

| Returning-User Dashboard (Dark Mode) | Profile & Privacy (`/profile`) |
| --- | --- |
| ![Dashboard Dark](docs/screenshots/21_dashboard_dark_desktop.png) | ![Profile & Privacy](docs/screenshots/18_profile_privacy_desktop.png) |

| Onboarding Mobile (390×844) | Dashboard Mobile (390×844) |
| --- | --- |
| ![Onboarding Mobile](docs/screenshots/19_onboarding_mobile.png) | ![Dashboard Mobile](docs/screenshots/20_dashboard_mobile.png) |

---

## Running Tests

```bash
cd backend
pytest -v
```

Latest verified run: **37 passed in 9.49s** (includes onboarding/skip persistence, password change & reauthenticated deletion, user-scoped JSON data export excluding password hashes, authoritative DB AI-consent blocking payload overrides, interview relevance-gating regressions, empirical semantic calibration checks, PII-free requirement evidence, builder PDF/DOCX exports, AI chat assistant, mocked JSearch `/search-v2` dedup/cache/429 tests, recruiting/learning context filtering, contradictory alias/negation handling, and cross-user privacy isolation).

Alembic migration `0001_initial_schema -> 0002_user_onboarding` (plus downgrade & re-upgrade) verified against a disposable SQLite database, confirming pre-existing user rows are backfilled with `onboarding_completed = TRUE` so returning accounts skip onboarding.

End-to-end browser verification (headless Chrome via Playwright across all 14 pages + desktop/dark/mobile viewports):

```bash
# Legacy smoke script
python backend/tests/e2e_playwright_verify.py

# Onboarding, dashboard, JWT invalidation, rate-limit & privacy suite against Docker (http://localhost:8080)
RESAI_E2E_BASE_URL=http://localhost:8080 CAPTURE_SCREENSHOTS=0 python backend/tests/e2e_onboarding_docker.py
```

Latest verified run: **15/15 workflows passed** (including `off_topic_caught: true`, Resume Editor suggestion application, and AI Assistant Q&A), `0` console errors, `0` page errors, `0` failed API requests, `0` mobile horizontal overflow.

Frontend production build check (code-split via `React.lazy`):

```bash
cd frontend
npm run build
```

Latest verified run: **`tsc -b && vite build` succeeded in 9.18s** (main chunk `195.17 kB` / `62.59 kB` gzipped).

Docker Compose config validation: `docker compose config --quiet` exited `0` *(live container startup requires starting Docker Desktop Engine first).*

---

## Security and Responsible AI

ResAi 2.0 incorporates security, privacy, and responsible AI practices throughout its application architecture.

### Application Security

- JWT-based authentication and bcrypt password hashing.
- Token invalidation on logout and password changes.
- User-scoped data access and authenticated account isolation.
- API rate limiting and file validation.
- Password-reauthenticated permanent account deletion.
- Personal data export and configurable privacy settings.

### Responsible AI

- Explicit user consent before external Gemini AI processing.
- Personally Identifiable Information (PII) sanitization.
- Prompt-injection detection and mitigation.
- Grounded resume optimization without fabricated achievements.
- Explainable matching scores with supporting evidence.
- Context-aware skill extraction and negation detection.
- Interview answer relevance validation.
- Deterministic fallback when external AI services are unavailable.

### Reliability

- API timeout handling and bounded retry mechanisms.
- Embedding caching and job-search TTL caching.
- Duplicate job-posting detection.
- Automated backend and end-to-end testing.
- Transparent handling of external API failures and quota limits.

ResAi provides career guidance and estimated resume compatibility scores, not automated hiring decisions or guarantees of employment.

## Deployment & Operational Considerations

- **Memory footprint**: `all-MiniLM-L6-v2` + CPU PyTorch typically uses ~400–650 MB RAM during inference. Small 512 MB free-tier containers should either set `ENABLE_SENTENCE_TRANSFORMERS=false` or use a 1–2 GB RAM tier (e.g., Render Starter, Railway, Fly.io, Cloud Run).
- **Cold start**: First embedding request downloads (~80 MB) and loads `all-MiniLM-L6-v2` into memory; pre-cache the model during Docker build or warm up on startup for lower latency.
- **API quotas**: Gemini API usage is strictly opt-in via user consent + `GEMINI_API_KEY`. When rate-limited or unset, all AI features fall back smoothly to the deterministic local engine.

## Known Limitations

- Multi-column PDF column detection uses a vertical gutter heuristic; heavily stylized graphic resumes or tables may still reorder text imperfectly.
- Automated resume quality checks evaluate extracted text only and cannot verify visual typography, margins, icons, or whitespace balance.
- Cross-Encoder reranking is off by default to keep CPU response times snappy on laptops.
- Guest-mode records share the unauthenticated workspace bucket in a local database; create an account for isolated multi-user storage.
- Benchmark metrics reflect a small synthetic dataset rather than a large annotated hiring corpus.



---

## Author

### Sai Srinidhi

B.Tech Computer Science Undergraduate  
Indian Institute of Information Technology, Lucknow

- Interested in Software Engineering, Machine Learning, NLP, and Generative AI.
- Amazon ML Summer School Selectee.
- 3x Hackathon Winner.
- Passionate about building scalable, intelligent, and user-centric applications.

[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github)](https://github.com/srinidhi-iiitl)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin)](https://www.linkedin.com/in/sai-srinidhi-719935333/)
[![Email](https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:pedagamallasrinidhi@gmail.com)

---

If you find this project useful, consider giving the repository a star!
