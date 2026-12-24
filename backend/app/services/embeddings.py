"""
Lazy-loaded, cached semantic embedding & reranking engine.

Primary backend: Sentence-Transformers (`all-MiniLM-L6-v2`) with optional
Cross-Encoder reranker (`cross-encoder/ms-marco-MiniLM-L-6-v2`).
Automatic fallback: TF-IDF + SVD lexical-semantic vectors when sentence-transformers
or model weights are unavailable (e.g., offline environments or tight CI memory),
always reporting the active backend transparently.
"""
from __future__ import annotations

import hashlib
import re
import threading
from collections import OrderedDict
from typing import Optional

_PII_SCRUB_PATTERNS = [
    re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"https?://\S+|www\.\S+|(?:github|linkedin|gitlab|leetcode|kaggle)\.com/\S+", re.IGNORECASE),
    re.compile(r"(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{2,5}\)?[\s.\-]?)\d{3,5}[\s.\-]?\d{3,5}\b"),
]


def scrub_pii(text: str) -> str:
    """Remove contact details (emails, URLs, phone numbers) so PII never enters semantic matching or evidence."""
    cleaned = text or ""
    for pat in _PII_SCRUB_PATTERNS:
        cleaned = pat.sub(" ", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("embeddings")


class _EmbeddingCache:
    """Thread-safe bounded LRU cache keyed by SHA-256 of normalized text + backend."""

    def __init__(self, max_size: int = 512) -> None:
        self._max_size = max_size
        self._store: OrderedDict[str, np.ndarray] = OrderedDict()
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[np.ndarray]:
        with self._lock:
            val = self._store.get(key)
            if val is not None:
                self._store.move_to_end(key)
                self.hits += 1
                return val
            self.misses += 1
            return None

    def put(self, key: str, value: np.ndarray) -> None:
        with self._lock:
            self._store[key] = value
            self._store.move_to_end(key)
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self.hits = 0
            self.misses = 0


class SemanticEmbeddingService:
    """
    Provides cached sentence embeddings, chunked document similarity,
    requirement-level semantic matching, and optional Cross-Encoder reranking.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._st_model = None
        self._st_attempted = False
        self._st_error: Optional[str] = None
        self._ce_model = None
        self._ce_attempted = False
        self._cache = _EmbeddingCache(max_size=get_settings().embedding_cache_size)

    def _ensure_st_model(self):
        settings = get_settings()
        if not settings.enable_sentence_transformers:
            return None
        if self._st_attempted:
            return self._st_model
        with self._lock:
            if self._st_attempted:
                return self._st_model
            self._st_attempted = True
            try:
                from sentence_transformers import SentenceTransformer

                self._st_model = SentenceTransformer(settings.embedding_model_name, device="cpu")
                logger.info(
                    "Loaded Sentence-BERT embedding model",
                    extra={"extra_data": {"model": settings.embedding_model_name}},
                )
            except Exception as exc:
                self._st_error = str(exc)[:200]
                logger.warning(
                    "Sentence-BERT unavailable; falling back to lexical TF-IDF similarity",
                    extra={"extra_data": {"reason": self._st_error}},
                )
                self._st_model = None
            return self._st_model

    def _ensure_cross_encoder(self):
        settings = get_settings()
        if not settings.enable_cross_encoder:
            return None
        if self._ce_attempted:
            return self._ce_model
        with self._lock:
            if self._ce_attempted:
                return self._ce_model
            self._ce_attempted = True
            try:
                from sentence_transformers import CrossEncoder

                self._ce_model = CrossEncoder(settings.cross_encoder_model_name, device="cpu")
                logger.info(
                    "Loaded Cross-Encoder reranker",
                    extra={"extra_data": {"model": settings.cross_encoder_model_name}},
                )
            except Exception as exc:
                logger.warning("Cross-Encoder unavailable", extra={"extra_data": {"reason": str(exc)[:180]}})
                self._ce_model = None
            return self._ce_model

    @property
    def active_backend(self) -> str:
        settings = get_settings()
        if not settings.enable_sentence_transformers:
            return "tfidf_fallback (disabled)"
        if self._st_attempted:
            return settings.embedding_model_name if self._st_model is not None else "tfidf_fallback"
        # Do not force-download just to report status
        try:
            import sentence_transformers  # noqa: F401
            return f"{settings.embedding_model_name} (lazy)"
        except ImportError:
            return "tfidf_fallback"

    @property
    def cache_stats(self) -> dict:
        return {"hits": self._cache.hits, "misses": self._cache.misses, "size": len(self._cache._store)}

    def _hash_text(self, model_tag: str, text: str) -> str:
        return hashlib.sha256(f"{model_tag}::{text}".encode("utf-8", errors="ignore")).hexdigest()

    def encode_texts(self, texts: list[str]) -> tuple[Optional[np.ndarray], str]:
        """
        Encode a batch of texts using Sentence-BERT with LRU caching.
        Returns (embeddings_matrix_or_None, backend_label).
        """
        if not texts:
            return None, "none"
        model = self._ensure_st_model()
        if model is None:
            return None, "tfidf_fallback"

        model_tag = get_settings().embedding_model_name
        results: list[Optional[np.ndarray]] = [None] * len(texts)
        missing_idx: list[int] = []
        missing_texts: list[str] = []

        for idx, t in enumerate(texts):
            norm = (t or "").strip()
            key = self._hash_text(model_tag, norm)
            cached = self._cache.get(key)
            if cached is not None:
                results[idx] = cached
            else:
                missing_idx.append(idx)
                missing_texts.append(norm)

        if missing_texts:
            encoded = model.encode(
                missing_texts,
                normalize_embeddings=True,
                show_progress_bar=False,
                batch_size=32,
            )
            encoded = np.asarray(encoded, dtype=np.float32)
            for pos, orig_idx in enumerate(missing_idx):
                vec = encoded[pos]
                results[orig_idx] = vec
                self._cache.put(self._hash_text(model_tag, missing_texts[pos]), vec)

        return np.vstack(results), model_tag  # type: ignore[arg-type]

    def chunk_text(self, text: str, max_words: int = 160, overlap_words: int = 30) -> list[str]:
        """
        Intelligent line/paragraph-aware chunking so long resumes and JDs
        are never silently truncated at model token limits.
        """
        if not text or not text.strip():
            return []
        words = text.split()
        if len(words) <= max_words:
            return [text.strip()]

        # Prefer splitting along paragraphs/bullets first
        paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
        chunks: list[str] = []
        buf: list[str] = []
        buf_words = 0

        for para in paragraphs:
            pw = para.split()
            if buf_words + len(pw) > max_words and buf:
                chunks.append(" ".join(buf))
                # Carry overlap words for context continuity
                tail = " ".join(buf).split()[-overlap_words:] if overlap_words > 0 else []
                buf = [" ".join(tail)] if tail else []
                buf_words = len(tail)
            if len(pw) > max_words:
                # Split oversized single paragraph
                for start in range(0, len(pw), max_words - overlap_words):
                    sub = pw[start : start + max_words]
                    if sub:
                        chunks.append(" ".join(sub))
                buf, buf_words = [], 0
            else:
                buf.append(para)
                buf_words += len(pw)

        if buf:
            chunks.append(" ".join(buf))
        return chunks

    def _tfidf_pair_similarity(self, text_a: str, text_b: str) -> float:
        if not text_a.strip() or not text_b.strip():
            return 0.0
        try:
            vec = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
                token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9+#.\-]{1,}\b",
            )
            mat = vec.fit_transform([text_a, text_b])
            sim = float(cosine_similarity(mat[0], mat[1])[0][0])
            return max(0.0, min(1.0, sim))
        except ValueError:
            return 0.0

    def similarity(self, text_a: str, text_b: str) -> tuple[float, str]:
        """Compute semantic cosine similarity between two texts (using chunking if long)."""
        if not text_a.strip() or not text_b.strip():
            return 0.0, "none"

        chunks_a = self.chunk_text(text_a)
        chunks_b = self.chunk_text(text_b)
        all_texts = chunks_a + chunks_b
        emb, backend = self.encode_texts(all_texts)

        if emb is None:
            return self._tfidf_pair_similarity(text_a, text_b), "tfidf_fallback"

        emb_a = emb[: len(chunks_a)]
        emb_b = emb[len(chunks_a) :]
        sim_mat = np.matmul(emb_a, emb_b.T)
        # Bidirectional max-mean similarity rewards full coverage without dilution
        jd_to_res = float(sim_mat.max(axis=0).mean())
        res_to_jd = float(sim_mat.max(axis=1).mean())
        score = 0.65 * jd_to_res + 0.35 * res_to_jd
        return max(0.0, min(1.0, score)), backend

    def match_requirements_semantically(
        self,
        requirements: list[str],
        resume_chunks: list[str],
        top_k: int = 1,
    ) -> tuple[list[dict], str]:
        """
        Match each JD requirement/responsibility sentence against resume chunks.
        Returns best supporting chunk + similarity score + optional Cross-Encoder score.
        """
        if not requirements or not resume_chunks:
            return [], "none"

        all_texts = requirements + resume_chunks
        emb, backend = self.encode_texts(all_texts)
        results: list[dict] = []

        if emb is not None:
            req_emb = emb[: len(requirements)]
            res_emb = emb[len(requirements) :]
            sim_mat = np.matmul(req_emb, res_emb.T)

            ce = self._ensure_cross_encoder()
            for i, req in enumerate(requirements):
                row = sim_mat[i]
                best_idx = int(np.argmax(row))
                best_sim = float(max(0.0, min(1.0, row[best_idx])))
                evidence = resume_chunks[best_idx][:260]
                ce_score: Optional[float] = None
                if ce is not None:
                    # Rerank top-3 candidates for this requirement
                    top_indices = np.argsort(row)[::-1][:3]
                    pairs = [(req, resume_chunks[int(j)]) for j in top_indices]
                    try:
                        logits = ce.predict(pairs)
                        best_pos = int(np.argmax(logits))
                        best_idx = int(top_indices[best_pos])
                        evidence = resume_chunks[best_idx][:260]
                        raw_logit = float(logits[best_pos])
                        # Logistic squash for readable 0..1 relevance
                        ce_score = round(float(1.0 / (1.0 + np.exp(-raw_logit))), 3)
                    except Exception:
                        ce_score = None

                level = "strong" if best_sim >= 0.55 else ("partial" if best_sim >= 0.35 else "weak")
                results.append(
                    {
                        "requirement": req[:240],
                        "similarity": round(best_sim * 100, 1),
                        "cross_encoder_score": round(ce_score * 100, 1) if ce_score is not None else None,
                        "alignment": level,
                        "best_resume_evidence": evidence,
                    }
                )
            return results, backend

        # TF-IDF fallback per requirement
        try:
            vec = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
                token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9+#.\-]{1,}\b",
            )
            corpus = requirements + resume_chunks
            mat = vec.fit_transform(corpus)
            req_mat = mat[: len(requirements)]
            res_mat = mat[len(requirements) :]
            sim_mat = cosine_similarity(req_mat, res_mat)
            for i, req in enumerate(requirements):
                row = sim_mat[i]
                best_idx = int(np.argmax(row))
                best_sim = float(max(0.0, min(1.0, row[best_idx])))
                level = "strong" if best_sim >= 0.35 else ("partial" if best_sim >= 0.18 else "weak")
                results.append(
                    {
                        "requirement": req[:240],
                        "similarity": round(best_sim * 100, 1),
                        "cross_encoder_score": None,
                        "alignment": level,
                        "best_resume_evidence": resume_chunks[best_idx][:260],
                    }
                )
        except ValueError:
            pass
        return results, "tfidf_fallback"

    def rank_texts(self, query_text: str, candidate_texts: list[str]) -> tuple[list[float], str]:
        """Rank candidate texts against a query using FAISS (if available) or cosine dot-product."""
        if not candidate_texts:
            return [], "none"
        emb, backend = self.encode_texts([query_text] + candidate_texts)
        if emb is not None:
            q_vec = emb[0:1].astype(np.float32)
            c_mat = emb[1:].astype(np.float32)
            try:
                import faiss  # type: ignore

                dim = c_mat.shape[1]
                index = faiss.IndexFlatIP(dim)
                index.add(c_mat)
                scores, indices = index.search(q_vec, len(candidate_texts))
                out = [0.0] * len(candidate_texts)
                for s, idx in zip(scores[0], indices[0]):
                    if 0 <= idx < len(out):
                        out[idx] = float(max(0.0, min(1.0, s)))
                return out, f"{backend}+faiss"
            except ImportError:
                sims = np.matmul(c_mat, q_vec.T).reshape(-1)
                return [float(max(0.0, min(1.0, s))) for s in sims], backend

        # TF-IDF fallback across the whole batch (proper multi-doc IDF!)
        try:
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            mat = vec.fit_transform([query_text] + candidate_texts)
            sims = cosine_similarity(mat[0], mat[1:])[0]
            return [float(max(0.0, min(1.0, s))) for s in sims], "tfidf_fallback"
        except ValueError:
            return [0.0] * len(candidate_texts), "tfidf_fallback"


# Singleton cached instance across the app lifecycle
embedding_service = SemanticEmbeddingService()
