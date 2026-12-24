FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# System dependencies for pdfplumber/lxml/psycopg2 and healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch first to avoid pulling multi-GB CUDA wheels
RUN pip install --upgrade pip && \
    pip install --index-url https://download.pytorch.org/whl/cpu torch

COPY requirements.txt .
RUN pip install --extra-index-url https://download.pytorch.org/whl/cpu \
        -r requirements.txt && \
    python -m spacy download en_core_web_sm || true

# Create non-root user and writable Hugging Face cache directory
RUN useradd --create-home --shell /bin/bash resai && \
    mkdir -p /app/.cache/huggingface && \
    chown -R resai:resai /app

COPY --chown=resai:resai . .
USER resai

# Pre-download all-MiniLM-L6-v2 (~80MB) so first request has zero download delay
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2', device='cpu')" || true

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
