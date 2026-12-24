"""
Expanded held-out evaluation comparing:
  - Baseline v1: original root `matcher.py` + `skills.py`
  - ResAi 2.0 Hybrid: empirically calibrated Sentence-BERT (`all-MiniLM-L6-v2`) + PII-free chunking + 163-skill taxonomy

STRICT SPLIT:
  - Calibration bounds (0.14, 0.87) derived strictly from `CALIBRATION_PAIRS`.
  - All reported ranking/extraction/latency metrics measured on held-out `EVAL_JDS` x `EVAL_RESUMES` (32 pairs).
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

import matcher as v1_matcher  # type: ignore
import skills as v1_skills  # type: ignore
from app.core.config import get_settings
from app.services.embeddings import embedding_service
from app.services.matcher import MINILM_COS_CEIL, MINILM_COS_FLOOR, run_hybrid_match
from app.services.resume_parser import parse_resume_text
from app.services.skill_extractor import extract_negated_skills, extract_skills_with_context
from benchmark.expanded_dataset import CALIBRATION_PAIRS, EVAL_JDS, EVAL_RESUMES


def ndcg_at_k(rels: list[int], k: int = 3) -> float:
    dcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(rels[:k]))
    ideal = sorted(rels, reverse=True)[:k]
    idcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def mrr(rels: list[int], thresh: int = 2) -> float:
    for i, r in enumerate(rels):
        if r >= thresh:
            return 1.0 / (i + 1)
    return 0.0


def prf(preds: list[set[str]], gts: list[set[str]]) -> dict:
    tp = fp = fn = 0
    for p, g in zip(preds, gts):
        tp += len(p & g)
        fp += len(p - g)
        fn += len(g - p)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn}


def main() -> None:
    os.environ["ENABLE_SENTENCE_TRANSFORMERS"] = "true"
    get_settings.cache_clear()

    # Skill extraction PRF on held-out eval resumes
    v1_s = [v1_skills.extract_skills(r["text"]) for r in EVAL_RESUMES]
    v2_s = [set(extract_skills_with_context(r["text"]).keys()) for r in EVAL_RESUMES]
    gts = [r["skills_gt"] for r in EVAL_RESUMES]

    # Ranking v1
    v1_ndcg, v1_mrr = [], []
    t0 = time.perf_counter()
    for jd in EVAL_JDS:
        rows = sorted(
            [(v1_matcher.calculate_match_profile(r["text"], jd["text"]).get("overall_match_percent", 0), r["relevance"][jd["id"]]) for r in EVAL_RESUMES],
            key=lambda x: -x[0],
        )
        rels = [x[1] for x in rows]
        v1_ndcg.append(ndcg_at_k(rels, 3))
        v1_mrr.append(mrr(rels, 2))
    v1_ms = ((time.perf_counter() - t0) * 1000) / (len(EVAL_JDS) * len(EVAL_RESUMES))

    # Warm-up MiniLM
    parsed = [parse_resume_text(r["text"]).to_dict() for r in EVAL_RESUMES]
    _ = embedding_service.similarity("warm up", "sentence")

    # Ranking v2
    v2_ndcg, v2_mrr = [], []
    hard_neg_scores, strong_scores, unrelated_scores = [], [], []
    backend_used = ""
    t1 = time.perf_counter()
    for jd in EVAL_JDS:
        rows = []
        for r, pr in zip(EVAL_RESUMES, parsed):
            res = run_hybrid_match(pr, jd["text"])
            backend_used = res["embedding_backend"]
            sc = res["overall_score"]
            rel = r["relevance"][jd["id"]]
            rows.append((sc, rel, r["id"]))
            if r["id"] == "r_hard_negative_keyword_list":
                hard_neg_scores.append(sc)
            if r["id"] == "r_unrelated_chef":
                unrelated_scores.append(sc)
            if rel == 3:
                strong_scores.append(sc)
        rows.sort(key=lambda x: -x[0])
        rels = [x[1] for x in rows]
        v2_ndcg.append(ndcg_at_k(rels, 3))
        v2_mrr.append(mrr(rels, 2))
    v2_ms = ((time.perf_counter() - t1) * 1000) / (len(EVAL_JDS) * len(EVAL_RESUMES))

    print(json.dumps({
        "calibration_split": {
            "num_pairs": len(CALIBRATION_PAIRS),
            "derived_minilm_floor": MINILM_COS_FLOOR,
            "derived_minilm_ceil": MINILM_COS_CEIL,
        },
        "held_out_eval_split": {
            "num_jds": len(EVAL_JDS),
            "num_resumes": len(EVAL_RESUMES),
            "total_pairs": len(EVAL_JDS) * len(EVAL_RESUMES),
        },
        "v1_tfidf_baseline": {
            "ndcg_at_3": round(sum(v1_ndcg) / len(v1_ndcg), 4),
            "mrr": round(sum(v1_mrr) / len(v1_mrr), 4),
            "skill_extraction": prf(v1_s, gts),
            "avg_latency_ms_per_pair": round(v1_ms, 2),
        },
        "v2_hybrid_engine": {
            "embedding_backend": backend_used,
            "ndcg_at_3": round(sum(v2_ndcg) / len(v2_ndcg), 4),
            "mrr": round(sum(v2_mrr) / len(v2_mrr), 4),
            "skill_extraction": prf(v2_s, gts),
            "avg_latency_ms_per_pair": round(v2_ms, 2),
            "mean_score_strong_match": round(sum(strong_scores) / len(strong_scores), 1),
            "mean_score_hard_negative_recruiter": round(sum(hard_neg_scores) / len(hard_neg_scores), 1),
            "mean_score_unrelated_chef": round(sum(unrelated_scores) / len(unrelated_scores), 1),
            "cache_stats": embedding_service.cache_stats,
        },
        "contradictory_eval_resume": [
            {"skill": n["canonical"], "contradictory": n["contradictory"]}
            for n in extract_negated_skills(EVAL_RESUMES[1]["text"])
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
