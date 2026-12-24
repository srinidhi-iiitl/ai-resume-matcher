"""
Synthetic benchmark dataset of resumes and job descriptions with known
graded relevance labels (0=unrelated, 1=partial, 2=good, 3=strong) and
ground-truth technical skill sets (including special chars & aliases).
"""

BENCHMARK_JDS: list[dict] = [
    {
        "id": "jd_backend_ai",
        "title": "Backend & AI Software Engineer",
        "text": (
            "Backend & AI Software Engineer (2-4 years experience)\n"
            "Responsibilities:\n"
            "- Design production REST APIs with Python, FastAPI, and PostgreSQL.\n"
            "- Build NLP semantic search pipelines using Sentence Transformers, Scikit-learn, and vector databases.\n"
            "- Containerize services using Docker, automate pytest tests in CI/CD.\n"
            "Required:\n"
            "- Python, FastAPI, PostgreSQL, SQL, REST API, Docker, Git, NLP, Machine Learning, pytest.\n"
            "Preferred:\n"
            "- Kubernetes, Redis, AWS, React, RAG.\n"
        ),
        "ground_truth_skills": {
            "python", "fastapi", "postgresql", "sql", "rest api", "docker", "git", "nlp",
            "machine learning", "pytest", "kubernetes", "redis", "aws", "react", "rag",
            "embeddings", "scikit-learn", "vector databases", "ci/cd",
        },
    },
    {
        "id": "jd_frontend",
        "title": "Senior Frontend Engineer",
        "text": (
            "Senior Frontend Developer (3+ years)\n"
            "Responsibilities:\n"
            "- Build responsive, accessible web dashboards in React, TypeScript, and Tailwind CSS.\n"
            "- Optimize Vite bundle size and maintain Jest and Playwright tests.\n"
            "Required:\n"
            "- JavaScript, TypeScript, React, HTML, CSS, Tailwind CSS, REST API, Git.\n"
            "Preferred:\n"
            "- Next.js, Redux, Web Accessibility, Jest, Playwright.\n"
        ),
        "ground_truth_skills": {
            "javascript", "typescript", "react", "html", "css", "tailwind css",
            "rest api", "git", "next.js", "redux", "accessibility", "jest", "playwright",
            "vite", "responsive design",
        },
    },
    {
        "id": "jd_systems_cpp",
        "title": "Systems & Distributed Backend Engineer",
        "text": (
            "Systems Software Engineer (2+ years)\n"
            "Required:\n"
            "- Strong C++, C#, .NET, Linux, Data Structures, Algorithms, and Distributed Systems.\n"
            "- Experience with Docker, SQL, and Git.\n"
            "Preferred:\n"
            "- Kubernetes, gRPC, Go, Prometheus.\n"
        ),
        "ground_truth_skills": {
            "c++", "c#", ".net", "linux", "data structures", "algorithms",
            "distributed systems", "docker", "sql", "git", "kubernetes", "grpc", "go", "prometheus",
        },
    },
]

BENCHMARK_RESUMES: list[dict] = [
    {
        "id": "res_ml_backend",
        "text": (
            "Ananya Rao\nananya@example.com\n\n"
            "SUMMARY\nBackend & ML engineer with 3 years of experience deploying NLP services and APIs.\n\n"
            "SKILLS\nPython, FastAPI, Postgres, SQL, Docker, Git, sklearn, ML, NLP, pytest, Redis, AWS, REST API, RAG, Sentence-BERT, CI/CD\n\n"
            "EXPERIENCE\nSoftware Engineer | Vector Labs | 2023 - Present\n"
            "- Engineered FastAPI microservices backed by PostgreSQL handling 30k req/day.\n"
            "- Built semantic retrieval pipelines using Sentence-BERT, Scikit-learn, and FAISS.\n"
            "- Automated pytest suites inside GitHub Actions CI/CD pipelines and deployed on AWS.\n\n"
            "PROJECTS\nRAG Document Search\n"
            "- Implemented chunked embeddings retrieval with FastAPI, Redis caching, and Docker.\n\n"
            "EDUCATION\nB.Tech Computer Science | 2019 - 2023"
        ),
        "skills_gt": {
            "python", "fastapi", "postgresql", "sql", "docker", "git", "scikit-learn",
            "machine learning", "nlp", "pytest", "redis", "aws", "rest api", "rag",
            "embeddings", "ci/cd", "vector databases",
        },
        "relevance": {"jd_backend_ai": 3, "jd_frontend": 0, "jd_systems_cpp": 1},
    },
    {
        "id": "res_paraphrase_ai",
        "text": (
            "Rohan Mehta\nrohan@example.com\n\n"
            "SUMMARY\nApplied scientist focused on information retrieval, neural language models, and cloud web APIs.\n\n"
            "SKILLS\nPy, Flask, MySQL, Transformers, PyTorch, spaCy, Embeddings, Docker, Git\n\n"
            "EXPERIENCE\nApplied ML Engineer | SearchCore | 2022 - Present\n"
            "- Created dense semantic search endpoints in Python serving millions of queries.\n"
            "- Trained transformer models for text matching and relevance reranking.\n"
            "- No experience with Kubernetes or Terraform.\n\n"
            "PROJECTS\nHybrid Resume Ranker\n"
            "- Combined lexical TF-IDF signals with neural sentence vectors for ranking tasks.\n\n"
            "EDUCATION\nM.S. Data Science | 2020 - 2022"
        ),
        "skills_gt": {
            "python", "flask", "mysql", "transformers", "pytorch", "spacy",
            "embeddings", "docker", "git", "tf-idf", "information retrieval", "nlp",
        },
        "relevance": {"jd_backend_ai": 2, "jd_frontend": 0, "jd_systems_cpp": 0},
    },
    {
        "id": "res_frontend_specialist",
        "text": (
            "Priya Kapoor\npriya@example.com\n\n"
            "SUMMARY\nFrontend engineer with 4 years building accessible SaaS web interfaces.\n\n"
            "SKILLS\nJS, TS, ReactJS, Next.js, HTML5, CSS3, Tailwind, Redux, Vite, Jest, Playwright, Git, REST API, a11y\n\n"
            "EXPERIENCE\nFrontend Engineer | PixelWorks | 2022 - Present\n"
            "- Architected responsive React and TypeScript analytics dashboards reducing load time by 38%.\n"
            "- Built accessible UI primitives tested with Jest and Playwright E2E suites.\n\n"
            "PROJECTS\nDesign System Kit\n"
            "- Created Tailwind CSS and React components with WCAG keyboard support.\n\n"
            "EDUCATION\nB.E. Software Engineering | 2018 - 2022"
        ),
        "skills_gt": {
            "javascript", "typescript", "react", "next.js", "html", "css", "tailwind css",
            "redux", "vite", "jest", "playwright", "git", "rest api", "accessibility",
            "responsive design",
        },
        "relevance": {"jd_backend_ai": 1, "jd_frontend": 3, "jd_systems_cpp": 0},
    },
    {
        "id": "res_systems_cpp",
        "text": (
            "Vikram Joshi\nvikram@example.com\n\n"
            "SUMMARY\nSystems programmer specializing in low-latency C++ and distributed services.\n\n"
            "SKILLS\nC++, C#, .NET, C, Linux, Data Structures, Algorithms, Distributed Systems, Docker, SQL, Git, gRPC, Go\n\n"
            "EXPERIENCE\nSystems Engineer | CoreNet | 2021 - Present\n"
            "- Engineered high-throughput C++ and Go microservices over gRPC on Linux.\n"
            "- Built enterprise tooling using C# and .NET with SQL persistence.\n\n"
            "PROJECTS\nDistributed KV Store\n"
            "- Implemented Raft-inspired replication in C++ with Docker Compose integration tests.\n\n"
            "EDUCATION\nB.Tech Computer Science | 2017 - 2021"
        ),
        "skills_gt": {
            "c++", "c#", ".net", "c", "linux", "data structures", "algorithms",
            "distributed systems", "docker", "sql", "git", "grpc", "go", "microservices",
        },
        "relevance": {"jd_backend_ai": 1, "jd_frontend": 0, "jd_systems_cpp": 3},
    },
    {
        "id": "res_general_non_tech",
        "text": (
            "Kiran Patel\nkiran@example.com\n\n"
            "SUMMARY\nOperations and retail store manager with team scheduling and vendor coordination skills.\n\n"
            "EXPERIENCE\nStore Manager | Metro Retail | 2020 - Present\n"
            "- Coordinated inventory audits, staff rosters, and customer escalation handling.\n"
            "- Worked on quarterly sales spreadsheets using Excel.\n\n"
            "EDUCATION\nB.A. Business Administration | 2016 - 2019"
        ),
        "skills_gt": {"excel"},
        "relevance": {"jd_backend_ai": 0, "jd_frontend": 0, "jd_systems_cpp": 0},
    },
]
