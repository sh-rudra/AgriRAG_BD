from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import Settings
from src.rag_chain import Retriever, valid_citation_ids
from src.lang import is_agricultural_query

MODEL_THRESHOLDS = {
    "intfloat/multilingual-e5-small": 0.79,
    "Qwen/Qwen3-Embedding-0.6B": 0.36,
}


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round((len(ordered) - 1) * fraction))]


def evaluate(model: str, threshold: float, top_k: int) -> dict:
    settings = Settings(embedding_model=model, abstain_threshold=threshold, top_k=top_k)
    load_started = time.perf_counter()
    retriever = Retriever(settings)
    load_ms = (time.perf_counter() - load_started) * 1000
    questions = [json.loads(line) for line in (ROOT / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines() if line]
    hits: dict[str, list[bool]] = defaultdict(list)
    latencies: list[float] = []
    oos_abstentions: list[bool] = []
    in_scope_answered: list[bool] = []
    citation_checks: list[bool] = []
    details = []
    for item in questions:
        started = time.perf_counter()
        found = retriever.search(item["question"], top_k, item.get("crop"))
        elapsed = (time.perf_counter() - started) * 1000
        latencies.append(elapsed)
        score = found[0]["score"] if found else -1.0
        abstained = (not is_agricultural_query(item["question"])) or score < threshold
        if item["out_of_scope"]:
            oos_abstentions.append(abstained)
            hit = None
        else:
            hit = any(x["document_id"] == item["expected_source"] for x in found)
            in_scope_answered.append(not abstained)
            if not abstained and found:
                # Deterministically exercise the same ID validator used after generation.
                citation_checks.append(valid_citation_ids("Grounded fixture [1].", len(found)) == {1})
            hits["overall"].append(hit)
            hits[item["language"]].append(hit)
            if item.get("cross_lingual"):
                hits["cross_lingual"].append(hit)
        details.append({"id": item["id"], "hit": hit, "abstained": abstained, "top_score": round(score, 4), "latency_ms": round(elapsed, 1)})
    rate = lambda values: round(100 * sum(values) / len(values), 1) if values else None
    return {
        "model": model,
        "threshold": threshold,
        "hit_at_k": {key: rate(value) for key, value in hits.items()},
        "abstention_precision_oos": rate(oos_abstentions),
        "in_scope_answer_rate": rate(in_scope_answered),
        "citation_mapping_validity": rate(citation_checks),
        "mean_retrieval_ms": round(statistics.mean(latencies), 1),
        "p95_retrieval_ms": round(percentile(latencies, 0.95), 1),
        "index_load_ms": round(load_ms, 1),
        "details": details,
    }


def write_report(results: list[dict], top_k: int) -> None:
    lines = [
        "# Retrieval evaluation", "",
        "Evaluation is deterministic and makes no paid LLM calls. Citation syntax/ID mapping is covered by tests; answer faithfulness still requires human review.", "",
        f"| Model | hit@{top_k} overall | Bangla | English | Cross-lingual | OOS abstention | In-scope answered | Citation-ID validity* | Mean retrieval | p95 retrieval | Index load |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        hits = result["hit_at_k"]
        lines.append(
            f"| {result['model']} | {hits.get('overall')}% | {hits.get('bn')}% | "
            f"{hits.get('en')}% | {hits.get('cross_lingual')}% | "
            f"{result['abstention_precision_oos']}% | {result['in_scope_answer_rate']}% | "
            f"{result['citation_mapping_validity']}% | {result['mean_retrieval_ms']} ms | "
            f"{result['p95_retrieval_ms']} ms | {result['index_load_ms']} ms |"
        )
    lines.extend(["", "*Citation-ID validity uses a deterministic cited fixture and the production validator; it does not measure LLM faithfulness.", "", "## Per-question results", ""])
    for result in results:
        lines.extend([f"### {result['model']}", "", "| ID | Hit | Abstained | Top score | Latency |", "|---|---:|---:|---:|---:|"])
        for row in result["details"]:
            lines.append(f"| {row['id']} | {row['hit']} | {row['abstained']} | {row['top_score']} | {row['latency_ms']} ms |")
        lines.append("")
    (ROOT / "eval" / "results.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=["intfloat/multilingual-e5-small", "Qwen/Qwen3-Embedding-0.6B"])
    parser.add_argument("--threshold", type=float, default=None, help="Override the calibrated per-model threshold")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    results = []
    for model in args.models:
        try:
            threshold = args.threshold if args.threshold is not None else MODEL_THRESHOLDS[model]
            results.append(evaluate(model, threshold, args.top_k))
        except (FileNotFoundError, ValueError) as exc:
            print(f"Skipping {model}: {exc}")
    if not results:
        raise SystemExit("No matching index was available")
    write_report(results, args.top_k)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

