"""
Expanded synthetic benchmark with STRICT separation between:
  1. CALIBRATION set — used ONLY to derive/validate semantic cosine scaling bounds.
  2. EVALUATION set — held-out test set (hard negatives, unrelated roles, paraphrases,
     missing skills, contradictory evidence) used to report final honest metrics.
"""

CALIBRATION_PAIRS: list[dict] = [
    # Unrelated (label 0)
    {"label": 0, "resume": "Retail store manager scheduling shifts, cashier training, inventory audits, vendor invoices, customer refunds.", "jd": "Backend software engineer building REST APIs with Python, FastAPI, PostgreSQL, Docker, and Kubernetes."},
    {"label": 0, "resume": "Licensed civil engineer supervising concrete pouring, highway grading, surveying, rebar inspection, and crane safety.", "jd": "Frontend React developer creating accessible TypeScript dashboards with Tailwind CSS and Playwright."},
    {"label": 0, "resume": "Registered nurse managing triage, medication administration, patient vitals, and electronic health records.", "jd": "DevOps engineer automating CI/CD pipelines, Terraform infrastructure, Kubernetes clusters, and Prometheus monitoring."},
    # Weak / Adjacent (label 1)
    {"label": 1, "resume": "Data analyst using Excel pivot tables, basic SQL queries, Tableau dashboards, and monthly sales reporting.", "jd": "Deep learning research engineer training PyTorch transformer models with CUDA optimization and distributed training."},
    {"label": 1, "resume": "Frontend developer with HTML, CSS, JavaScript, React, and responsive design experience building marketing sites.", "jd": "Backend systems engineer designing C++ distributed storage engines, gRPC microservices, and Raft consensus."},
    {"label": 1, "resume": "IT support specialist handling Windows laptops, Active Directory resets, printer troubleshooting, and ticket queues.", "jd": "Cloud security engineer implementing OAuth 2.0, IAM least privilege, Terraform modules, and Kubernetes RBAC."},
    # Good / Paraphrased (label 2)
    {"label": 2, "resume": "Applied NLP developer creating dense neural text lookup APIs with Python, Flask, PyTorch, transformers, and spaCy.", "jd": "Machine learning engineer building semantic search pipelines, sentence embeddings, and FastAPI inference endpoints."},
    {"label": 2, "resume": "Software engineer building TypeScript web apps using Vue.js, CSS Grid, REST APIs, Git, and automated Vitest tests.", "jd": "Frontend engineer developing modern SPAs in React, TypeScript, Tailwind CSS, REST APIs, and Jest testing."},
    {"label": 2, "resume": "Backend developer writing Java Spring Boot APIs with MySQL, RabbitMQ queues, Docker containers, and Jenkins pipelines.", "jd": "Backend engineer designing Python FastAPI microservices backed by PostgreSQL, Redis, Docker, and GitHub Actions."},
    # Strong / Direct Match (label 3)
    {"label": 3, "resume": "Backend AI engineer with 3 years experience in Python, FastAPI, PostgreSQL, Docker, pytest, CI/CD, Scikit-learn, NLP, Sentence-BERT embeddings, and FAISS vector search.", "jd": "Backend & AI Software Engineer (2-4 years): build REST APIs with Python, FastAPI, PostgreSQL, Docker, pytest CI/CD, and NLP semantic search using Sentence Transformers and vector databases."},
    {"label": 3, "resume": "Senior frontend engineer with 4 years building accessible React, TypeScript, Next.js, Tailwind CSS, Redux dashboards tested with Jest and Playwright.", "jd": "Senior Frontend Engineer (3+ years): build responsive, accessible dashboards in React, TypeScript, Tailwind CSS, Next.js, Redux, Jest, and Playwright."},
    {"label": 3, "resume": "Systems engineer with 4 years in C++, C#, .NET, Go, Linux, gRPC microservices, Distributed Systems, Docker, Kubernetes, and Prometheus observability.", "jd": "Systems & Distributed Backend Engineer: strong C++, C#, .NET, Linux, Data Structures, Distributed Systems, Docker, Kubernetes, gRPC, Go, and Prometheus."},
]


EVAL_JDS: list[dict] = [
    {
        "id": "eval_ml_backend",
        "title": "ML & Backend API Engineer",
        "text": (
            "ML & Backend API Engineer (2-4 years)\n"
            "Responsibilities:\n"
            "- Architect RESTful backend APIs with Python, FastAPI, and PostgreSQL.\n"
            "- Implement dense semantic retrieval and NLP ranking pipelines using embeddings and Scikit-learn.\n"
            "- Package applications in Docker containers and run automated pytest suites in CI/CD.\n"
            "Required:\n"
            "- Python, FastAPI, PostgreSQL, SQL, REST API, Docker, Git, NLP, Machine Learning, pytest.\n"
            "Preferred:\n"
            "- Kubernetes, Redis, AWS, Vector Databases.\n"
        ),
    },
    {
        "id": "eval_frontend_ts",
        "title": "Frontend TypeScript Engineer",
        "text": (
            "Frontend TypeScript Engineer (2-5 years)\n"
            "Responsibilities:\n"
            "- Develop accessible, mobile-responsive web dashboards using React, TypeScript, and Tailwind CSS.\n"
            "- Maintain unit and E2E test suites using Jest and Playwright.\n"
            "Required:\n"
            "- JavaScript, TypeScript, React, HTML, CSS, Tailwind CSS, Git, REST API.\n"
            "Preferred:\n"
            "- Next.js, Redux, Web Accessibility, Jest, Playwright.\n"
        ),
    },
    {
        "id": "eval_devops_cloud",
        "title": "DevOps & Cloud Platform Engineer",
        "text": (
            "DevOps & Cloud Platform Engineer (3+ years)\n"
            "Responsibilities:\n"
            "- Manage Kubernetes clusters, Terraform IaC modules, and AWS cloud infrastructure.\n"
            "- Build CI/CD pipelines, Linux automation scripts, and Prometheus/Grafana observability.\n"
            "Required:\n"
            "- Linux, Docker, Kubernetes, AWS, Terraform, CI/CD, Git, Bash.\n"
            "Preferred:\n"
            "- Prometheus, Nginx, Python, Ansible.\n"
        ),
    },
    {
        "id": "eval_data_eng",
        "title": "Data Platform Engineer",
        "text": (
            "Data Platform Engineer (2-4 years)\n"
            "Responsibilities:\n"
            "- Build reliable ETL/ELT pipelines with Python, SQL, Apache Spark, and Airflow.\n"
            "- Maintain analytical data warehouses and Kafka event streaming workflows.\n"
            "Required:\n"
            "- Python, SQL, Data Engineering, ETL, Apache Spark, Airflow, PostgreSQL, Docker.\n"
            "Preferred:\n"
            "- Apache Kafka, Data Warehousing, AWS, Scala.\n"
        ),
    },
]


EVAL_RESUMES: list[dict] = [
    {
        "id": "r_ml_strong",
        "text": (
            "Neha Verma\nneha@example.com | +91 90000 11111\n\n"
            "SUMMARY\nBackend & ML engineer with 3 years building APIs and NLP search services.\n\n"
            "SKILLS\nPython, FastAPI, Postgres, SQL, REST API, Docker, Git, NLP, ML, sklearn, pytest, Redis, AWS, FAISS, CI/CD\n\n"
            "EXPERIENCE\nBackend Engineer | RankLabs | 2023 - Present\n"
            "- Built FastAPI APIs backed by PostgreSQL serving 25k req/day.\n"
            "- Deployed Sentence-BERT and Scikit-learn semantic search improving recall by 24%.\n"
            "- Automated pytest integration tests in GitHub Actions CI/CD.\n\n"
            "PROJECTS\nHybrid Vector Search\n- Combined TF-IDF and dense embeddings in Docker with Redis caching.\n\n"
            "EDUCATION\nB.Tech CS | 2019 - 2023"
        ),
        "skills_gt": {
            "python", "fastapi", "postgresql", "sql", "rest api", "docker", "git",
            "nlp", "machine learning", "scikit-learn", "pytest", "redis", "aws",
            "vector databases", "ci/cd", "embeddings", "tf-idf", "caching",
        },
        "relevance": {"eval_ml_backend": 3, "eval_frontend_ts": 0, "eval_devops_cloud": 1, "eval_data_eng": 1},
    },
    {
        "id": "r_ml_paraphrase_contradict",
        "text": (
            "Arjun Nair\narjun@example.com\n\n"
            "SUMMARY\nApplied AI engineer focused on neural language understanding, ranking, and cloud web APIs.\n\n"
            "SKILLS\nPy, Flask, MySQL, Transformers, PyTorch, spaCy, k8s, Docker, Git\n\n"
            "EXPERIENCE\nApplied Scientist | LinguaAI | 2022 - Present\n"
            "- Engineered dense vector text retrieval endpoints serving semantic queries at low latency.\n"
            "- Fine-tuned encoder models for document matching and reranking.\n"
            "- No experience with Kubernetes or Terraform in production.\n\n"
            "PROJECTS\nNeural Document Ranker\n- Built chunked semantic similarity indexing for long technical PDFs.\n\n"
            "EDUCATION\nM.S. Machine Learning | 2020 - 2022"
        ),
        # Note: Kubernetes is explicitly denied so it MUST NOT be in confirmed ground truth!
        "skills_gt": {
            "python", "flask", "mysql", "transformers", "pytorch", "spacy",
            "docker", "git", "machine learning", "embeddings",
        },
        "relevance": {"eval_ml_backend": 2, "eval_frontend_ts": 0, "eval_devops_cloud": 0, "eval_data_eng": 0},
    },
    {
        "id": "r_hard_negative_keyword_list",
        "text": (
            "Chris Demo\nchris@example.com\n\n"
            "SUMMARY\nTechnical recruiter coordinating engineering interviews and candidate pipelines.\n\n"
            "EXPERIENCE\nSenior Tech Recruiter | HireFast | 2021 - Present\n"
            "- Screened resumes mentioning Python, FastAPI, PostgreSQL, Docker, Kubernetes, AWS, React, and TypeScript.\n"
            "- Managed hiring calendars and interview feedback debriefs across engineering teams.\n\n"
            "EDUCATION\nB.A. Psychology | 2016 - 2020"
        ),
        # Hard negative: mentions tech names in recruiting context, NOT relevant as an engineer!
        "skills_gt": {
            "python", "fastapi", "postgresql", "docker", "kubernetes", "aws", "react", "typescript",
        },
        "relevance": {"eval_ml_backend": 0, "eval_frontend_ts": 0, "eval_devops_cloud": 0, "eval_data_eng": 0},
    },
    {
        "id": "r_frontend_strong",
        "text": (
            "Meera Iyer\nmeera@example.com\n\n"
            "SUMMARY\nFrontend engineer with 4 years delivering accessible SaaS web applications.\n\n"
            "SKILLS\nJS, TS, ReactJS, Next.js, HTML5, CSS3, Tailwind, Redux, Jest, Playwright, Git, REST API, a11y\n\n"
            "EXPERIENCE\nFrontend Engineer | CanvasUI | 2022 - Present\n"
            "- Built responsive React and TypeScript dashboards cutting bundle size by 35%.\n"
            "- Maintained automated Jest and Playwright E2E regression tests.\n\n"
            "PROJECTS\nAccessible Component System\n- Created WCAG-compliant Tailwind CSS UI primitives.\n\n"
            "EDUCATION\nB.E. Computer Science | 2018 - 2022"
        ),
        "skills_gt": {
            "javascript", "typescript", "react", "next.js", "html", "css", "tailwind css",
            "redux", "jest", "playwright", "git", "rest api", "accessibility", "responsive design",
        },
        "relevance": {"eval_ml_backend": 0, "eval_frontend_ts": 3, "eval_devops_cloud": 0, "eval_data_eng": 0},
    },
    {
        "id": "r_devops_strong",
        "text": (
            "Dev Kulkarni\ndev@example.com\n\n"
            "SUMMARY\nCloud & DevOps engineer with 4 years automating container platforms and observability.\n\n"
            "SKILLS\nLinux, Docker, Kubernetes, k8s, AWS, Terraform, CI/CD, Git, Bash, Prometheus, Nginx, Python, Ansible\n\n"
            "EXPERIENCE\nPlatform Engineer | InfraGrid | 2022 - Present\n"
            "- Operated multi-AZ Kubernetes clusters on AWS provisioned via modular Terraform.\n"
            "- Built GitHub Actions CI/CD pipelines and Prometheus/Grafana alerting dashboards.\n\n"
            "PROJECTS\nZero-Downtime Deploy Kit\n- Automated Docker builds, Nginx ingress rules, and Ansible server hardening.\n\n"
            "EDUCATION\nB.Tech Information Technology | 2018 - 2022"
        ),
        "skills_gt": {
            "linux", "docker", "kubernetes", "aws", "terraform", "ci/cd", "git",
            "bash", "prometheus", "nginx", "python", "ansible", "devops",
        },
        "relevance": {"eval_ml_backend": 1, "eval_frontend_ts": 0, "eval_devops_cloud": 3, "eval_data_eng": 1},
    },
    {
        "id": "r_data_eng_strong",
        "text": (
            "Sana Khan\nsana@example.com\n\n"
            "SUMMARY\nData engineer with 3 years designing batch and streaming ETL pipelines.\n\n"
            "SKILLS\nPython, SQL, Data Engineering, ETL, PySpark, Airflow, PostgreSQL, Docker, Kafka, Snowflake, AWS, Scala\n\n"
            "EXPERIENCE\nData Engineer | StreamFlow | 2023 - Present\n"
            "- Built idempotent Airflow DAGs and PySpark jobs loading 2TB/day into Snowflake.\n"
            "- Implemented Kafka streaming pipelines with PostgreSQL state checkpoints.\n\n"
            "PROJECTS\nClickstream Lakehouse\n- Automated incremental ETL validation in Docker on AWS.\n\n"
            "EDUCATION\nB.Tech Data Science | 2019 - 2023"
        ),
        "skills_gt": {
            "python", "sql", "data engineering", "etl", "apache spark", "airflow",
            "postgresql", "docker", "apache kafka", "data warehousing", "aws", "scala",
            "data science",
        },
        "relevance": {"eval_ml_backend": 1, "eval_frontend_ts": 0, "eval_devops_cloud": 1, "eval_data_eng": 3},
    },
    {
        "id": "r_unrelated_chef",
        "text": (
            "Marco Demo\nmarco@example.com\n\n"
            "SUMMARY\nExecutive chef specializing in seasonal menu design and kitchen operations.\n\n"
            "EXPERIENCE\nHead Chef | Bistro Nine | 2019 - Present\n"
            "- Led a 10-person kitchen brigade, supplier ordering, and food safety audits.\n"
            "- Designed tasting menus and managed weekly food cost margins."
        ),
        "skills_gt": set(),
        "relevance": {"eval_ml_backend": 0, "eval_frontend_ts": 0, "eval_devops_cloud": 0, "eval_data_eng": 0},
    },
    {
        "id": "r_special_chars",
        "text": (
            "Elena Demo\nelena@example.com\n\n"
            "SKILLS\nC++, C#, .NET, Node.js, Next.js, SQL, Git\n\n"
            "EXPERIENCE\nSoftware Developer | StackCorp | 2023 - Present\n"
            "- Maintained C# and .NET internal web services alongside Node.js APIs and C++ parsers."
        ),
        "skills_gt": {"c++", "c#", ".net", "node.js", "next.js", "sql", "git"},
        "relevance": {"eval_ml_backend": 1, "eval_frontend_ts": 1, "eval_devops_cloud": 0, "eval_data_eng": 0},
    },
]
