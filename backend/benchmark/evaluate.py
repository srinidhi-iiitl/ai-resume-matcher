"""
Reproducible evaluation script comparing:
  - Baseline v1: original repo `matcher.py` + `skills.py` (TF-IDF + 22-skill regex)
  - ResAi 2.0 Hybrid: structured parser + 17-domain skill extractor + Sentence-BERT (all-MiniLM-L6-v2)

Reports actual measured NDCG@3, MRR, skill extraction Precision/Recall/F1, and latency.
Run from repo root:
    python backend/benchmark/evaluate.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BACKEND_DIR = os.path.join(REPO_ROOT, "backend")
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, BACKEND_DIR)

# Import legacy v1 implementation directly from repo root
import matcher as v1_matcher  # type: ignore
import skills as v1_skills  # type: ignore

# Import ResAi 2.0 modules
from app.core.config import get_settings
from app.services.embeddings import embedding_service
from app.services.matcher import run_hybrid_match
from app.services.resume_parser import parse_resume_text
from app.services.skill_extractor import extract_negated_skills, extract_skills_with_context
from benchmark.dataset import BENCHMARK_JDS, BENCHMARK_RESUMES


def ndcg_at_k(relevances: list[int], k: int = 3) -> float:
    dcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(relevances[:k]))
    ideal = sorted(relevances, reverse=True)[:k]
    idcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def mrr_score(relevances: list[int], threshold: int = 2) -> float:
    for i, r in enumerate(relevances):
        if r >= threshold:
            return 1.0 / (i + 1)
    return 0.0


def eval_skill_prf(pred_sets: list[set[str]], gt_sets: list[set[str]]) -> dict:
    tp = fp = fn = 0
    for pred, gt in zip(pred_sets, gt_sets):
        tp += len(pred & gt)
        fp += len(pred - gt)
        fn += len(gt - pred)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn}


def main() -> None:
    os.environ.setdefault("ENABLE_SENTENCE_TRANSFORMERS", "true")
    get_settings.cache_clear()

    # Skill extraction comparison (across all benchmark resumes)
    v1_preds = [v1_skills.extract_skills(r["text"]) for r in BENCHMARK_RESUMES]
    v2_preds = [set(extract_skills_with_context(r["text"]).keys()) for r in BENCHMARK_RESUMES]
    gts = [r["skills_gt"] for r in BENCHMARK_RESUMES]

    v1_skill_metrics = eval_skill_prf(v1_preds, gts)
    v2_skill_metrics = eval_skill_prf(v2_preds, gts)

    # Check special-character & negation failure cases
    special_check_text = "Skills: C++, C#, .NET, Node.js, JS, ML, k8s. No experience with Kubernetes."
    v1_special = sorted(v1_skills.extract_skills(special_check_text))
    v2_special = sorted(extract_skills_with_context(special_check_text).keys())
    v2_neg_audit = [
        {"skill": n["canonical"], "contradictory": n["contradictory"], "terms": n["matched_terms"]}
        for n in extract_negated_skills(special_check_text)
    ]

    # Ranking comparison
    v1_ndcgs, v2_ndcgs = [], []
    v1_mrrs, v2_mrrs = [], []

    t0 = time.perf_counter()
    for jd in BENCHMARK_JDS:
        scored = []
        for r in BENCHMARK_RESUMES:
            res = v1_matcher.calculate_match_profile(r["text"], jd["text"])
            scored.append((res.get("overall_match_percent", 0.0), r["relevance"][jd["id"]]))
        scored.sort(key=lambda x: -x[0])
        rels = [x[1] for x in scored]
        v1_ndcgs.append(ndcg_at_k(rels, 3))
        v1_mrrs.append(mrr_score(rels, 2))
    v1_ms = ((time.perf_counter() - t0) * 1000) / (len(BENCHMARK_JDS) * len(BENCHMARK_RESUMES))

    # Warm-up v2 embedding model once so latency reflects steady-state runtime
    parsed_resumes = [parse_resume_text(r["text"]).to_dict() for r in BENCHMARK_RESUMES]
    _ = embedding_service.similarity("warm up sentence", "another sentence")

    t1 = time.perf_counter()
    backend_used = "unknown"
    for jd in BENCHMARK_JDS:
        scored = []
        for r, pr in zip(BENCHMARK_RESUMES, parsed_resumes):
            res = run_hybrid_match(pr, jd["text"])
            backend_used = res["embedding_backend"]
            scored.append((res["overall_score"], r["relevance"][jd["id"]]))
        scored.sort(key=lambda x: -x[0])
        rels = [x[1] for x in scored]
        v2_ndcgs.append(ndcg_at_k(rels, 3))
        v2_mrrs.append(mrr_score(rels, 2))
    v2_ms = ((time.perf_counter() - t1) * 1000) / (len(BENCHMARK_JDS) * len(BENCHMARK_RESUMES))

    report = {
        "dataset": {
            "num_jds": len(BENCHMARK_JDS),
            "num_resumes": len(BENCHMARK_RESUMES),
            "total_pairs": len(BENCHMARK_JDS) * len(BENCHMARK_RESUMES),
        },
        "v1_tfidf_baseline": {
            "ndcg_at_3": round(sum(v1_ndcgs) / len(v1_ndcgs), 4),
            "mrr": round(sum(v1_mrrs) / len(v1_mrrs), 4),
            "skill_extraction": v1_skill_metrics,
            "avg_latency_ms_per_pair": round(v1_ms, 2),
        },
        "v2_hybrid_engine": {
            "embedding_backend": backend_used,
            "ndcg_at_3": round(sum(v2_ndcgs) / len(v2_ndcgs), 4),
            "mrr": round(sum(v2_mrrs) / len(v2_mrrs), 4),
            "skill_extraction": v2_skill_metrics,
            "avg_latency_ms_per_pair": round(v2_ms, 2),
            "cache_stats": embedding_service.cache_stats,
        },
        "edge_case_audit": {
            "input": special_check_text,
            "v1_extracted": v1_special,
            "v2_confirmed": v2_special,
            "v2_negated_or_contradictory": v2_neg_audit,
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
