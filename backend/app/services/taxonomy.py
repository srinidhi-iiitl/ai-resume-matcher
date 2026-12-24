"""
Comprehensive, extensible skill taxonomy covering 17 domains,
with aliases, related/transferable skill edges, and learning guidance.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SkillEntry:
    canonical: str
    display_name: str
    category: str
    aliases: tuple[str, ...] = ()
    related: tuple[str, ...] = ()
    learning_tip: str = ""
    is_technical: bool = True


CATEGORY_LABELS: dict[str, str] = {
    "programming_languages": "Programming Languages",
    "frontend": "Frontend Development",
    "backend": "Backend Development",
    "databases": "Databases",
    "ai_ml": "AI & Machine Learning",
    "deep_learning": "Deep Learning",
    "nlp": "Natural Language Processing",
    "genai": "Generative AI",
    "cloud": "Cloud Computing",
    "devops": "DevOps & CI/CD",
    "cybersecurity": "Cybersecurity",
    "data_engineering": "Data Engineering",
    "distributed_systems": "Distributed Systems",
    "software_engineering": "Software Engineering",
    "testing": "Testing Frameworks",
    "dsa": "Data Structures & Algorithms",
    "soft_skills": "Professional & Soft Skills",
}


def _s(
    canonical: str,
    display: str,
    category: str,
    aliases: tuple[str, ...] = (),
    related: tuple[str, ...] = (),
    tip: str = "",
    is_technical: bool = True,
) -> SkillEntry:
    return SkillEntry(
        canonical=canonical,
        display_name=display,
        category=category,
        aliases=aliases,
        related=related,
        learning_tip=tip or f"Build a small end-to-end project using {display} and document measurable outcomes.",
        is_technical=is_technical,
    )


SKILL_ENTRIES: tuple[SkillEntry, ...] = (
    # --- Programming Languages ---
    _s("python", "Python", "programming_languages", ("py", "python3", "python 3"), ("pandas", "fastapi", "django", "scikit-learn"), "Practice Pythonic idioms, typing, async I/O, and packaging with pytest."),
    _s("javascript", "JavaScript", "programming_languages", ("js", "ecmascript", "es6", "es6+", "vanilla js"), ("typescript", "node.js", "react"), "Master closures, async/await, event loop, and modern ES2022+ syntax."),
    _s("typescript", "TypeScript", "programming_languages", ("ts",), ("javascript", "react", "node.js"), "Convert a JS project to strict TypeScript focusing on generics and discriminated unions."),
    _s("java", "Java", "programming_languages", ("core java", "java 17", "java 21", "jvm"), ("spring boot", "kotlin", "microservices"), "Review JVM internals, concurrency utilities, streams API, and Spring Boot integration."),
    _s("c++", "C++", "programming_languages", ("cpp", "c++17", "c++20"), ("c", "data structures", "algorithms", "rust"), "Focus on RAII, smart pointers, STL containers, move semantics, and memory profiling."),
    _s("c#", "C#", "programming_languages", ("csharp", "c-sharp"), (".net", "asp.net"), "Build a REST API in ASP.NET Core practicing LINQ, async/await, and dependency injection."),
    _s("c", "C", "programming_languages", ("ansi c", "c language"), ("c++", "linux", "operating systems"), "Practice pointers, manual memory management, and POSIX systems programming."),
    _s("go", "Go", "programming_languages", ("golang",), ("docker", "kubernetes", "microservices", "grpc"), "Implement concurrent worker pools using goroutines, channels, and context cancellation."),
    _s("rust", "Rust", "programming_languages", ("rustlang",), ("c++", "systems design"), "Complete Rustlings and build a CLI tool mastering ownership, lifetimes, and traits."),
    _s("kotlin", "Kotlin", "programming_languages", (), ("java", "spring boot"), "Explore coroutines, null safety, and Ktor or Spring Boot services."),
    _s("swift", "Swift", "programming_languages", ("swiftui",), ("objective-c",), "Build a sample iOS app using SwiftUI and async/await concurrency."),
    _s("ruby", "Ruby", "programming_languages", (), ("ruby on rails",), "Practice metaprogramming idioms and build a tested REST endpoint with Rails."),
    _s("php", "PHP", "programming_languages", ("php8",), ("laravel", "mysql"), "Learn modern typed PHP 8+ features and Composer dependency management."),
    _s("scala", "Scala", "programming_languages", (), ("apache spark", "java", "data engineering"), "Practice functional collections and integrate Scala with Apache Spark jobs."),
    _s("r", "R", "programming_languages", ("r language", "rstudio", "tidyverse"), ("statistics", "data visualization", "python"), "Use dplyr, ggplot2, and tidymodels for reproducible statistical analysis."),
    _s("sql", "SQL", "programming_languages", ("structured query language", "t-sql", "pl/sql"), ("postgresql", "mysql", "sqlite", "data warehousing"), "Master window functions, CTEs, query execution plans, and indexing strategies."),
    _s("bash", "Bash", "programming_languages", ("shell scripting", "sh", "zsh"), ("linux", "devops", "ci/cd"), "Write idempotent automation scripts with strict error handling (`set -euo pipefail`)."),
    _s("matlab", "MATLAB", "programming_languages", (), ("numpy", "statistics"), "Translate a signal processing or linear algebra workflow into reproducible scripts."),

    # --- Frontend Development ---
    _s("html", "HTML", "frontend", ("html5",), ("css", "accessibility"), "Focus on semantic HTML5 elements, forms, and ARIA landmark attributes."),
    _s("css", "CSS", "frontend", ("css3", "scss", "sass"), ("html", "tailwind css", "responsive design"), "Practice Flexbox, CSS Grid, custom properties, and responsive layout patterns."),
    _s("react", "React", "frontend", ("reactjs", "react.js"), ("next.js", "typescript", "redux", "javascript"), "Build a dashboard using hooks, memoization, suspense, and accessible component patterns."),
    _s("next.js", "Next.js", "frontend", ("nextjs", "next js"), ("react", "typescript", "node.js"), "Practice App Router, Server Components, SSR/ISR caching, and API route handlers."),
    _s("vue.js", "Vue.js", "frontend", ("vuejs", "vue", "vue 3"), ("javascript", "typescript", "nuxt.js"), "Build a state-driven SPA using Composition API and Pinia."),
    _s("angular", "Angular", "frontend", ("angularjs",), ("typescript", "rxjs", "javascript"), "Master standalone components, RxJS observables, and reactive forms."),
    _s("svelte", "Svelte", "frontend", ("sveltekit",), ("javascript", "typescript"), "Create a lightweight reactive app with SvelteKit routing."),
    _s("tailwind css", "Tailwind CSS", "frontend", ("tailwindcss", "tailwind"), ("css", "responsive design", "react"), "Design a reusable token-based design system with dark mode support."),
    _s("redux", "Redux", "frontend", ("redux toolkit", "rtk"), ("react", "typescript"), "Implement normalized client state and RTK Query caching."),
    _s("webpack", "Webpack", "frontend", (), ("vite", "javascript"), "Optimize bundle size with code splitting, tree shaking, and source map analysis."),
    _s("vite", "Vite", "frontend", (), ("react", "typescript", "webpack"), "Configure fast dev builds, proxy rules, and production chunk splitting."),
    _s("responsive design", "Responsive Design", "frontend", ("mobile-first", "responsive ui"), ("css", "tailwind css", "accessibility"), "Audit layouts across 360px, 768px, and 1440px breakpoints."),
    _s("accessibility", "Web Accessibility", "frontend", ("a11y", "wcag", "aria"), ("html", "react"), "Verify keyboard navigation, color contrast ratios, and screen-reader labels."),
    _s("bootstrap", "Bootstrap", "frontend", (), ("css", "html", "tailwind css"), "Migrate a legacy grid layout toward utility-first responsive tokens."),
    _s("storybook", "Storybook", "frontend", (), ("react", "design systems", "testing"), "Document UI component states, variants, and accessibility checks."),
    _s("graphql", "GraphQL", "frontend", ("apollo",), ("rest api", "node.js", "typescript"), "Build a typed schema with query depth limits and batched dataloaders."),
    _s("material ui", "Material UI", "frontend", ("mui",), ("react", "tailwind css"), "Customize theme palettes and accessible form controls."),
    _s("webSockets", "WebSockets", "frontend", ("websocket", "socket.io"), ("node.js", "fastapi", "distributed systems"), "Implement real-time bidirectional updates with reconnection backoff."),

    # --- Backend Development ---
    _s("node.js", "Node.js", "backend", ("nodejs", "node js", "node"), ("express", "typescript", "javascript"), "Understand the event loop, streams, worker threads, and graceful shutdown."),
    _s("express", "Express.js", "backend", ("expressjs", "express.js"), ("node.js", "rest api"), "Structure middleware cleanly with validation, structured logging, and error handling."),
    _s("nestjs", "NestJS", "backend", ("nest.js",), ("typescript", "node.js", "rest api"), "Build modular controllers, providers, guards, and DTO validation pipelines."),
    _s("fastapi", "FastAPI", "backend", ("fast api",), ("python", "pydantic", "rest api", "sqlalchemy"), "Use dependency injection, Pydantic v2 validation, async endpoints, and OpenAPI docs."),
    _s("flask", "Flask", "backend", (), ("python", "fastapi", "django", "sqlalchemy"), "Structure Flask apps using blueprints, app factories, and Gunicorn deployment."),
    _s("django", "Django", "backend", ("django rest framework", "drf"), ("python", "postgresql", "rest api"), "Master ORM query optimization (`select_related`), DRF serializers, and migrations."),
    _s("spring boot", "Spring Boot", "backend", ("spring", "spring framework"), ("java", "microservices", "rest api"), "Build stateless REST services with Spring Security, JPA, and Actuator health checks."),
    _s(".net", ".NET", "backend", ("dotnet", ".net core", "dot net"), ("c#", "asp.net"), "Build cross-platform Web APIs using minimal APIs and Entity Framework Core."),
    _s("asp.net", "ASP.NET", "backend", ("asp.net core", "aspnet"), (".net", "c#", "rest api"), "Practice middleware pipelines, authentication policies, and DI lifetimes."),
    _s("ruby on rails", "Ruby on Rails", "backend", ("rails",), ("ruby", "postgresql", "rest api"), "Optimize ActiveRecord queries and background jobs with Sidekiq."),
    _s("laravel", "Laravel", "backend", (), ("php", "mysql", "rest api"), "Build validated API resources, queues, and feature tests."),
    _s("rest api", "REST API", "backend", ("restful", "restful api", "rest apis", "web api"), ("fastapi", "openapi", "graphql"), "Apply idempotent HTTP semantics, pagination, versioning, and consistent error schemas."),
    _s("grpc", "gRPC", "backend", ("protobuf", "protocol buffers"), ("go", "microservices", "distributed systems"), "Define `.proto` contracts and implement unary and streaming RPCs."),
    _s("pydantic", "Pydantic", "backend", ("pydantic v2",), ("fastapi", "python"), "Use strict field validators, settings management, and schema generation."),
    _s("sqlalchemy", "SQLAlchemy", "backend", ("alembic",), ("python", "postgresql", "fastapi"), "Master async/sync sessions, eager loading, and Alembic schema migrations."),
    _s("celery", "Celery", "backend", (), ("redis", "rabbitmq", "python"), "Offload heavy jobs with retries, timeouts, and dead-letter queues."),
    _s("openapi", "OpenAPI", "backend", ("swagger",), ("rest api", "fastapi"), "Design contract-first API specs and generate typed client SDKs."),

    # --- Databases ---
    _s("postgresql", "PostgreSQL", "databases", ("postgres", "psql", "pgvector"), ("sql", "mysql", "sqlalchemy", "redis"), "Practice B-tree/GIN indexes, EXPLAIN ANALYZE, transactions, and pgvector."),
    _s("mysql", "MySQL", "databases", ("mariadb",), ("sql", "postgresql"), "Tune slow queries, composite indexes, and InnoDB isolation levels."),
    _s("sqlite", "SQLite", "databases", (), ("sql", "postgresql"), "Use WAL mode and proper connection scoping for local/embedded workloads."),
    _s("mongodb", "MongoDB", "databases", ("mongo",), ("nosql", "mongoose", "node.js"), "Design aggregation pipelines, compound indexes, and schema validation rules."),
    _s("redis", "Redis", "databases", (), ("caching", "celery", "distributed systems"), "Implement cache-aside patterns, TTL strategies, and atomic Lua/rate-limit counters."),
    _s("elasticsearch", "Elasticsearch", "databases", ("opensearch", "elastic"), ("distributed systems", "vector databases"), "Build hybrid BM25 + vector search indices with relevance tuning."),
    _s("cassandra", "Apache Cassandra", "databases", ("cassandra",), ("nosql", "distributed systems"), "Model partition keys around query patterns and understand eventual consistency."),
    _s("dynamodb", "DynamoDB", "databases", ("aws dynamodb",), ("aws", "nosql"), "Practice single-table design, GSIs, and conditional writes."),
    _s("firebase", "Firebase", "databases", ("firestore",), ("nosql", "google cloud"), "Configure Firestore security rules and compound queries."),
    _s("supabase", "Supabase", "databases", (), ("postgresql", "auth"), "Use Row Level Security policies with PostgreSQL functions."),
    _s("neo4j", "Neo4j", "databases", ("cypher", "graph database"), ("nosql", "databases"), "Model connected entities and write optimized Cypher traversals."),
    _s("nosql", "NoSQL", "databases", (), ("mongodb", "redis", "dynamodb", "cassandra"), "Compare CAP trade-offs and document vs key-value vs columnar modeling."),
    _s("vector databases", "Vector Databases", "databases", ("faiss", "pinecone", "chroma", "chromadb", "qdrant", "weaviate", "milvus"), ("rag", "embeddings", "postgresql"), "Benchmark ANN recall/latency across HNSW and IVF indices."),
    _s("oracle db", "Oracle DB", "databases", ("oracle database",), ("sql", "postgresql"), "Study execution plans, partitioning, and stored procedure optimization."),

    # --- AI & Machine Learning ---
    _s("machine learning", "Machine Learning", "ai_ml", ("ml", "machine-learning", "supervised learning", "unsupervised learning"), ("scikit-learn", "python", "deep learning", "statistics"), "Build end-to-end pipelines with proper CV splits, baselines, and error analysis."),
    _s("scikit-learn", "Scikit-learn", "ai_ml", ("sklearn", "scikit learn"), ("python", "machine learning", "pandas"), "Use ColumnTransformer, Pipelines, nested CV, and calibration curves."),
    _s("pandas", "Pandas", "ai_ml", (), ("numpy", "python", "data analysis"), "Practice vectorized transforms, groupby aggregations, and memory-efficient dtypes."),
    _s("numpy", "NumPy", "ai_ml", (), ("pandas", "scipy", "python"), "Master broadcasting, linear algebra operations, and vectorized array math."),
    _s("scipy", "SciPy", "ai_ml", (), ("numpy", "statistics"), "Apply optimization, hypothesis testing, and sparse matrix utilities."),
    _s("xgboost", "XGBoost", "ai_ml", ("gradient boosting", "lightgbm", "catboost"), ("scikit-learn", "machine learning", "feature engineering"), "Tune tree depth, learning rate, early stopping, and SHAP explanations."),
    _s("feature engineering", "Feature Engineering", "ai_ml", ("feature selection",), ("machine learning", "scikit-learn", "pandas"), "Avoid data leakage by fitting encoders and scalers strictly inside CV folds."),
    _s("statistics", "Statistics", "ai_ml", ("probability", "statistical analysis", "a/b testing", "hypothesis testing"), ("machine learning", "data analysis", "r"), "Review confidence intervals, p-values, Bayesian intuition, and experimental design."),
    _s("data science", "Data Science", "ai_ml", (), ("machine learning", "python", "statistics", "data visualization"), "Connect predictive metrics directly to business decisions and baseline comparisons."),
    _s("data analysis", "Data Analysis", "ai_ml", ("data analytics", "exploratory data analysis", "eda"), ("sql", "pandas", "data visualization", "excel"), "Structure EDA around hypotheses, data quality checks, and clear visual takeaways."),
    _s("data visualization", "Data Visualization", "ai_ml", ("matplotlib", "seaborn", "plotly", "tableau", "power bi", "powerbi"), ("data analysis", "python"), "Choose accessible chart types that highlight comparisons without visual clutter."),
    _s("excel", "Microsoft Excel", "ai_ml", ("spreadsheet", "pivot tables"), ("data analysis", "sql"), "Master pivot tables, XLOOKUP, Power Query, and structured reporting."),
    _s("mlops", "MLOps", "ai_ml", ("mlflow", "model deployment", "model monitoring", "wandb", "weights & biases"), ("docker", "ci/cd", "machine learning", "kubernetes"), "Track experiments, version datasets/models, and monitor data drift in production."),
    _s("computer vision", "Computer Vision", "ai_ml", ("opencv", "cv", "image processing", "object detection", "yolo"), ("pytorch", "deep learning", "tensorflow"), "Train and evaluate detection/classification models with augmentation and latency profiling."),
    _s("recommendation systems", "Recommendation Systems", "ai_ml", ("recommender systems", "collaborative filtering"), ("machine learning", "embeddings", "vector databases"), "Compare popularity, collaborative filtering, and two-tower retrieval baselines."),
    _s("time series", "Time Series Analysis", "ai_ml", ("forecasting", "arima", "prophet"), ("statistics", "pandas", "machine learning"), "Use walk-forward validation and seasonal decomposition to prevent leakage."),

    # --- Deep Learning ---
    _s("deep learning", "Deep Learning", "deep_learning", ("dl", "neural networks", "cnn", "rnn", "lstm"), ("pytorch", "tensorflow", "transformers"), "Study backpropagation, regularization, mixed precision, and diagnostic loss curves."),
    _s("pytorch", "PyTorch", "deep_learning", ("torch",), ("deep learning", "tensorflow", "transformers"), "Write clean training loops with DataLoader, schedulers, and checkpointing."),
    _s("tensorflow", "TensorFlow", "deep_learning", ("tf", "keras"), ("deep learning", "pytorch"), "Build modular Keras pipelines and export optimized SavedModel artifacts."),
    _s("transformers", "Transformers", "deep_learning", ("huggingface", "hugging face", "bert", "transformer"), ("nlp", "pytorch", "llm"), "Fine-tune and quantize encoder/decoder models with Hugging Face libraries."),
    _s("cuda", "CUDA", "deep_learning", ("gpu programming", "gpu optimization"), ("pytorch", "c++", "deep learning"), "Profile memory bandwidth, batch sizing, and fp16/bf16 throughput."),
    _s("onnx", "ONNX", "deep_learning", ("onnx runtime", "tensorrt"), ("pytorch", "mlops"), "Export trained models to ONNX Runtime for faster CPU inference."),

    # --- NLP ---
    _s("nlp", "Natural Language Processing", "nlp", ("natural language processing", "text mining", "text analytics"), ("spacy", "transformers", "embeddings", "scikit-learn"), "Combine classical lexical baselines (TF-IDF/BM25) with neural embeddings."),
    _s("spacy", "spaCy", "nlp", (), ("nlp", "python", "nltk"), "Use custom EntityRuler, Matcher, and efficient `nlp.pipe` batch processing."),
    _s("nltk", "NLTK", "nlp", (), ("nlp", "spacy", "python"), "Use NLTK for educational baselines, moving production pipelines to spaCy."),
    _s("embeddings", "Sentence Embeddings", "nlp", ("sentence-transformers", "sentence transformers", "sentence-bert", "sbert", "word2vec", "semantic search"), ("nlp", "vector databases", "transformers", "rag"), "Evaluate embedding recall/MRR on domain-specific retrieval benchmarks."),
    _s("tf-idf", "TF-IDF", "nlp", ("tfidf", "bm25"), ("nlp", "scikit-learn", "information retrieval"), "Combine sparse lexical matching with dense embeddings for hybrid retrieval."),
    _s("information retrieval", "Information Retrieval", "nlp", ("ir", "search ranking", "reranking", "cross-encoder"), ("embeddings", "elasticsearch", "rag"), "Measure ranking quality with NDCG@k, MRR, and Precision@k."),
    _s("named entity recognition", "Named Entity Recognition", "nlp", ("ner",), ("spacy", "nlp", "transformers"), "Annotate edge cases and measure entity-level precision, recall, and F1."),
    _s("sentiment analysis", "Sentiment Analysis", "nlp", ("text classification",), ("nlp", "scikit-learn", "transformers"), "Compare logistic regression baselines against fine-tuned transformers."),

    # --- Generative AI ---
    _s("generative ai", "Generative AI", "genai", ("genai", "gen ai"), ("llm", "rag", "prompt engineering"), "Build grounded, evaluated GenAI systems with clear safety guardrails and fallbacks."),
    _s("llm", "Large Language Models", "genai", ("large language models", "llms", "gpt", "gemini", "claude", "llama"), ("generative ai", "rag", "prompt engineering", "transformers"), "Learn structured outputs, token budgeting, latency trade-offs, and hallucination checks."),
    _s("rag", "Retrieval-Augmented Generation", "genai", ("retrieval augmented generation", "retrieval-augmented generation"), ("embeddings", "vector databases", "llm", "langchain"), "Optimize chunking, hybrid retrieval, reranking, and citation faithfulness."),
    _s("prompt engineering", "Prompt Engineering", "genai", ("few-shot prompting", "chain-of-thought"), ("llm", "generative ai"), "Design structured system prompts with strict schemas and prompt-injection tests."),
    _s("langchain", "LangChain", "genai", ("langgraph", "llamaindex"), ("rag", "llm", "python"), "Compare framework abstractions against clean direct SDK pipelines."),
    _s("fine-tuning", "Model Fine-Tuning", "genai", ("lora", "qlora", "peft", "rlhf"), ("transformers", "pytorch", "llm"), "Prepare curated evaluation sets before fine-tuning with LoRA/PEFT."),
    _s("ai agents", "AI Agents", "genai", ("agentic ai", "tool calling", "function calling"), ("llm", "langchain", "prompt engineering"), "Implement bounded tool execution, validation, retries, and human-in-the-loop checkpoints."),

    # --- Cloud Computing ---
    _s("aws", "AWS", "cloud", ("amazon web services", "ec2", "s3", "lambda", "aws lambda", "ecs", "eks", "rds", "sqs", "sns"), ("cloud computing", "docker", "terraform"), "Master IAM least privilege, VPC basics, serverless Lambda, and S3 lifecycle policies."),
    _s("google cloud", "Google Cloud Platform", "cloud", ("gcp", "cloud run", "bigquery", "gke", "vertex ai"), ("cloud computing", "docker", "kubernetes"), "Deploy containerized APIs on Cloud Run with Secret Manager and Cloud Logging."),
    _s("azure", "Microsoft Azure", "cloud", ("azure cloud", "aks", "azure functions"), ("cloud computing", ".net", "docker"), "Learn Azure AD/Entra ID, App Service, and managed Postgres services."),
    _s("cloud computing", "Cloud Computing", "cloud", ("serverless", "cloud architecture", "cloud native", "cloud-native"), ("aws", "google cloud", "azure", "docker"), "Understand auto-scaling, high availability, cost monitoring, and managed services."),
    _s("terraform", "Terraform", "cloud", ("iac", "infrastructure as code", "cloudformation", "pulumi"), ("aws", "devops", "kubernetes"), "Organize reusable modules with remote state locking and plan reviews."),

    # --- DevOps & CI/CD ---
    _s("docker", "Docker", "devops", ("docker compose", "containerization", "containers"), ("kubernetes", "ci/cd", "linux"), "Write multi-stage non-root Dockerfiles with healthchecks and small final images."),
    _s("kubernetes", "Kubernetes", "devops", ("k8s", "helm"), ("docker", "cloud computing", "devops"), "Practice deployments, probes, resource limits, ConfigMaps, and ingress rules."),
    _s("ci/cd", "CI/CD", "devops", ("github actions", "gitlab ci", "jenkins", "circleci", "continuous integration", "continuous delivery"), ("docker", "git", "devops"), "Automate linting, tests, security scans, and image builds on every pull request."),
    _s("git", "Git", "devops", ("version control",), ("github", "ci/cd"), "Use clean rebasing, conventional commits, bisect, and branch protection rules."),
    _s("github", "GitHub", "devops", ("gitlab", "bitbucket"), ("git", "ci/cd"), "Configure PR templates, Actions workflows, and Dependabot alerts."),
    _s("linux", "Linux", "devops", ("ubuntu", "debian", "unix"), ("bash", "docker", "networking"), "Master process inspection, permissions, systemd, SSH, and networking diagnostics."),
    _s("nginx", "Nginx", "devops", ("reverse proxy", "load balancer"), ("docker", "linux", "networking"), "Configure TLS termination, gzip, caching headers, and rate limiting."),
    _s("prometheus", "Prometheus", "devops", ("grafana", "observability", "opentelemetry", "monitoring"), ("devops", "kubernetes", "logging"), "Instrument golden signals: latency, traffic, errors, and saturation."),
    _s("ansible", "Ansible", "devops", (), ("linux", "terraform", "devops"), "Write idempotent playbooks for configuration management."),
    _s("devops", "DevOps", "devops", ("sre", "site reliability engineering"), ("docker", "kubernetes", "ci/cd", "linux"), "Focus on automation, SLOs, incident runbooks, and reproducible environments."),

    # --- Cybersecurity ---
    _s("cybersecurity", "Cybersecurity", "cybersecurity", ("information security", "infosec", "appsec", "application security"), ("owasp", "oauth", "encryption"), "Study threat modeling, secure defaults, and least-privilege access control."),
    _s("owasp", "OWASP", "cybersecurity", ("owasp top 10", "xss", "sql injection", "csrf"), ("cybersecurity", "authentication"), "Audit inputs, parameterized queries, output escaping, and upload validation."),
    _s("oauth", "OAuth 2.0", "cybersecurity", ("oauth2", "oidc", "openid connect", "sso"), ("jwt", "authentication", "cybersecurity"), "Understand authorization code + PKCE flows and token scoping."),
    _s("jwt", "JWT", "cybersecurity", ("json web token", "json web tokens"), ("oauth", "authentication", "rest api"), "Enforce short expirations, algorithm pinning, and secure secret rotation."),
    _s("authentication", "Authentication & Authorization", "cybersecurity", ("rbac", "abac", "iam", "access control"), ("oauth", "jwt", "cybersecurity"), "Implement bcrypt/Argon2 password hashing and row-level authorization checks."),
    _s("encryption", "Cryptography & Encryption", "cybersecurity", ("tls", "ssl", "https", "cryptography", "aes", "rsa"), ("cybersecurity", "networking"), "Use vetted libraries for TLS, key derivation, and secrets at rest."),
    _s("penetration testing", "Penetration Testing", "cybersecurity", ("pentesting", "vulnerability assessment", "ethical hacking"), ("cybersecurity", "owasp", "networking"), "Practice defensive fuzzing and static/dynamic security testing in CI."),

    # --- Data Engineering ---
    _s("data engineering", "Data Engineering", "data_engineering", ("data pipelines",), ("etl", "apache spark", "airflow", "sql"), "Design idempotent, observable pipelines with data quality contracts."),
    _s("etl", "ETL / ELT", "data_engineering", ("extract transform load", "elt", "dbt"), ("data engineering", "sql", "airflow"), "Implement incremental loads, deduplication, and schema evolution handling."),
    _s("apache spark", "Apache Spark", "data_engineering", ("pyspark", "spark"), ("data engineering", "scala", "python", "hadoop"), "Understand partitioning, shuffles, broadcast joins, and Parquet storage."),
    _s("apache kafka", "Apache Kafka", "data_engineering", ("kafka", "event streaming", "stream processing"), ("distributed systems", "data engineering", "rabbitmq"), "Master topics, consumer groups, offsets, and exactly-once/at-least-once semantics."),
    _s("airflow", "Apache Airflow", "data_engineering", ("apache airflow", "dag", "prefect", "dagster"), ("data engineering", "etl", "python"), "Build parameterized, retryable DAGs with SLA monitoring."),
    _s("data warehousing", "Data Warehousing", "data_engineering", ("snowflake", "redshift", "star schema", "data lake", "delta lake", "iceberg"), ("sql", "etl", "bigquery"), "Model fact/dimension tables optimized for analytical scan costs."),
    _s("rabbitmq", "RabbitMQ", "data_engineering", ("message queue", "message broker", "sqs"), ("apache kafka", "celery", "distributed systems"), "Use durable queues, dead-letter exchanges, and prefetch limits."),

    # --- Distributed Systems ---
    _s("distributed systems", "Distributed Systems", "distributed_systems", ("distributed computing",), ("microservices", "system design", "apache kafka", "redis"), "Study consensus basics, replication, sharding, idempotency, and failure modes."),
    _s("microservices", "Microservices", "distributed_systems", ("service mesh", "soa"), ("docker", "kubernetes", "rest api", "grpc"), "Balance service boundaries, distributed tracing, and circuit breakers."),
    _s("system design", "System Design", "distributed_systems", ("high-level design", "hld", "scalability", "software architecture"), ("distributed systems", "caching", "load balancing", "databases"), "Practice capacity estimation, bottleneck analysis, and explicit trade-offs."),
    _s("caching", "Caching", "distributed_systems", ("cdn", "memcached", "cache invalidation"), ("redis", "system design", "networking"), "Compare write-through, cache-aside, and stampede mitigation."),
    _s("networking", "Computer Networking", "distributed_systems", ("http", "http/2", "tcp/ip", "dns", "load balancing"), ("linux", "system design", "nginx"), "Understand TCP handshakes, TLS, latency budgets, and reverse proxies."),
    _s("operating systems", "Operating Systems", "distributed_systems", ("concurrency", "multithreading", "multiprocessing", "async"), ("c", "linux", "distributed systems"), "Master threads, locks, deadlocks, virtual memory, and I/O multiplexing."),

    # --- Software Engineering ---
    _s("software engineering", "Software Engineering", "software_engineering", ("software development", "sdlc"), ("system design", "git", "testing", "design patterns"), "Apply clean abstractions, code review rigor, and maintainable module boundaries."),
    _s("design patterns", "Design Patterns", "software_engineering", ("solid principles", "solid", "clean code", "clean architecture", "ddd"), ("oop", "software engineering", "system design"), "Use patterns pragmatically to decouple business logic from I/O."),
    _s("oop", "Object-Oriented Programming", "software_engineering", ("object oriented programming", "object-oriented"), ("java", "python", "c++", "design patterns"), "Favor composition over inheritance and program to clear interfaces."),
    _s("agile", "Agile / Scrum", "software_engineering", ("scrum", "kanban", "sprint"), ("jira", "communication"), "Break work into shippable slices with clear acceptance criteria."),
    _s("jira", "Jira", "software_engineering", ("linear", "confluence"), ("agile",), "Write concise technical tickets linking requirements, risks, and verification steps."),
    _s("technical documentation", "Technical Documentation", "software_engineering", ("documentation", "rfc", "adr", "readme"), ("openapi", "communication"), "Document architecture decisions, failure modes, and quick-start verification."),
    _s("code review", "Code Review", "software_engineering", ("peer review", "pull requests"), ("git", "software engineering"), "Focus reviews on correctness, edge cases, security, and maintainability."),
    _s("performance optimization", "Performance Optimization", "software_engineering", ("profiling", "latency optimization", "benchmarking"), ("caching", "sql", "system design"), "Always profile before optimizing and report before/after p50/p95 numbers."),

    # --- Testing Frameworks ---
    _s("pytest", "pytest", "testing", ("py.test",), ("python", "unit testing", "tdd"), "Use fixtures, parametrization, mocking, and coverage thresholds."),
    _s("unit testing", "Unit Testing", "testing", ("integration testing", "e2e testing", "end-to-end testing", "automated testing", "qa"), ("pytest", "jest", "tdd"), "Follow the testing pyramid with fast deterministic unit and API integration tests."),
    _s("tdd", "Test-Driven Development", "testing", ("test driven development",), ("unit testing", "pytest"), "Practice red-green-refactor cycles on core domain logic."),
    _s("jest", "Jest", "testing", ("vitest", "mocha", "chai"), ("javascript", "typescript", "react"), "Test React hooks, async flows, and component accessibility behavior."),
    _s("playwright", "Playwright", "testing", ("cypress", "selenium", "puppeteer"), ("unit testing", "javascript", "python"), "Write reliable E2E tests for critical user journeys using accessible selectors."),
    _s("junit", "JUnit", "testing", ("mockito",), ("java", "spring boot", "unit testing"), "Write isolated slice tests and Testcontainers integration tests."),
    _s("postman", "Postman", "testing", ("api testing", "k6", "locust"), ("rest api", "openapi"), "Automate contract checks and basic load/latency verification."),

    # --- Data Structures & Algorithms ---
    _s("data structures", "Data Structures", "dsa", ("dsa", "data structures and algorithms", "data structures & algorithms"), ("algorithms", "c++", "python", "java"), "Implement hash maps, trees, heaps, graphs, and tries from scratch."),
    _s("algorithms", "Algorithms", "dsa", ("dynamic programming", "dp", "graph algorithms", "greedy", "backtracking", "binary search"), ("data structures", "problem solving"), "Explain time/space complexity clearly and trace edge cases before coding."),
    _s("competitive programming", "Competitive Programming", "dsa", ("leetcode",), ("data structures", "algorithms"), "Practice articulating trade-offs concisely during timed problem solving."),

    # --- Professional & Soft Skills ---
    _s("communication", "Communication", "soft_skills", ("written communication", "verbal communication", "presentation skills"), ("collaboration", "leadership"), "Summarize complex technical trade-offs crisply for both engineers and stakeholders.", is_technical=False),
    _s("collaboration", "Team Collaboration", "soft_skills", ("teamwork", "cross-functional", "cross functional"), ("communication", "agile"), "Highlight shared ownership, pair programming, and cross-team delivery.", is_technical=False),
    _s("leadership", "Leadership", "soft_skills", ("mentoring", "mentorship", "tech lead", "team lead"), ("communication", "project management"), "Demonstrate influence through design docs, mentoring, and unblocking peers.", is_technical=False),
    _s("problem solving", "Problem Solving", "soft_skills", ("analytical thinking", "critical thinking", "troubleshooting", "debugging"), ("algorithms", "system design"), "Frame problems with root-cause evidence rather than guesswork.", is_technical=False),
    _s("project management", "Project Management", "soft_skills", ("stakeholder management", "roadmap planning"), ("agile", "leadership"), "Highlight scoping, milestone delivery, and measurable risk mitigation.", is_technical=False),
    _s("adaptability", "Adaptability", "soft_skills", ("fast learner", "self-motivated", "ownership", "time management"), ("communication",), "Illustrate adaptability with concrete examples of ramping up on new stacks.", is_technical=False),
)


# Fast lookup indices
SKILL_BY_CANONICAL: dict[str, SkillEntry] = {entry.canonical.lower(): entry for entry in SKILL_ENTRIES}

ALIAS_TO_CANONICAL: dict[str, str] = {}
for _entry in SKILL_ENTRIES:
    key = _entry.canonical.lower()
    ALIAS_TO_CANONICAL[key] = key
    ALIAS_TO_CANONICAL[_entry.display_name.lower()] = key
    for _alias in _entry.aliases:
        ALIAS_TO_CANONICAL[_alias.lower()] = key


def get_skill_entry(name: str) -> SkillEntry | None:
    if not name:
        return None
    canonical = ALIAS_TO_CANONICAL.get(name.strip().lower())
    return SKILL_BY_CANONICAL.get(canonical) if canonical else None


def normalize_skill_name(name: str) -> str:
    entry = get_skill_entry(name)
    return entry.canonical if entry else name.strip().lower()


def get_taxonomy_summary() -> dict:
    by_cat: dict[str, int] = {}
    for entry in SKILL_ENTRIES:
        by_cat[entry.category] = by_cat.get(entry.category, 0) + 1
    return {
        "total_skills": len(SKILL_ENTRIES),
        "total_aliases": len(ALIAS_TO_CANONICAL),
        "categories": [
            {"id": cat, "label": CATEGORY_LABELS.get(cat, cat), "count": count}
            for cat, count in sorted(by_cat.items())
        ],
    }
