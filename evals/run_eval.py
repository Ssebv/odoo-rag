"""Measure retrieval by mode and answers by citations, expected terms and refusals.

Writes evals/results.json. Use --retrieval-only to skip the slower answer evaluation.
"""
import json
import sys
import time
from pathlib import Path

from odoo_rag.answer import answer
from odoo_rag.metrics import mrr, p50, percentile, rank_of_hit, recall_at
from odoo_rag.retrieve import SPANISH, connect, search, to_english

HERE = Path(__file__).parent
MODES = ["keyword", "vector", "hybrid", "hybrid_translated"]


def load(name: str) -> list[dict]:
    return [json.loads(line) for line in (HERE / name).read_text(encoding="utf-8").splitlines() if line]


def evaluate_retrieval(conn, golden: list[dict]) -> dict:
    untranslated = [item["q"] for item in golden if item["lang"] == "es" and SPANISH.search(to_english(item["q"]))]
    if untranslated:
        raise SystemExit(f"translation failed for: {untranslated}")
    report = {}
    for mode in MODES:
        ranks = {"en": [], "es": []}
        latencies = []
        for item in golden:
            start = time.perf_counter()
            hits = search(conn, item["q"], mode=mode, k=10)
            latencies.append((time.perf_counter() - start) * 1000)
            ranks[item["lang"]].append(rank_of_hit(hits, item["source"], item["phrase"]))
        everything = ranks["en"] + ranks["es"]
        report[mode] = {
            "recall@1": round(recall_at(everything, 1), 3),
            "recall@5": round(recall_at(everything, 5), 3),
            "recall@10": round(recall_at(everything, 10), 3),
            "mrr": round(mrr(everything), 3),
            "recall@5_en": round(recall_at(ranks["en"], 5), 3),
            "recall@5_es": round(recall_at(ranks["es"], 5), 3),
            "latency_ms_p50": round(p50(latencies), 1),
            "latency_ms_p95": round(percentile(latencies, 0.95), 1),
        }
    return report


def evaluate_answers(conn, golden: list[dict], out_of_scope: list[dict]) -> dict:
    in_scope = [item for item in golden if item.get("terms")]
    valid = covered = wrongly_refused = 0
    times = []
    tokens = 0
    failures = []
    for item in in_scope:
        result = answer(item["q"], search(conn, item["q"]))
        times.append(result["seconds"])
        tokens += result["input_tokens"] + result["output_tokens"]
        has_terms = all(term.lower() in result["text"].lower() for term in item["terms"])
        valid += result["citations_valid"]
        covered += has_terms
        wrongly_refused += result["refused"]
        if not (result["citations_valid"] and has_terms) or result["refused"]:
            failures.append({"q": item["q"], "text": result["text"][:300]})
    refused = 0
    for item in out_of_scope:
        result = answer(item["q"], search(conn, item["q"]))
        times.append(result["seconds"])
        tokens += result["input_tokens"] + result["output_tokens"]
        refused += result["refused"]
        if not result["refused"]:
            failures.append({"q": item["q"], "text": result["text"][:300]})
    return {
        "questions_in_scope": len(in_scope),
        "questions_out_of_scope": len(out_of_scope),
        "citations_valid": round(valid / len(in_scope), 3),
        "expected_terms_present": round(covered / len(in_scope), 3),
        "wrongly_refused": round(wrongly_refused / len(in_scope), 3),
        "out_of_scope_refused": round(refused / len(out_of_scope), 3),
        "seconds_p50": round(p50(times), 1),
        "tokens_per_answer": round(tokens / len(times)),
        "failures": failures,
    }


def main() -> None:
    golden = load("golden.jsonl")
    report = {"questions": len(golden)}
    with connect() as conn:
        report["retrieval"] = evaluate_retrieval(conn, golden)
        if "--retrieval-only" not in sys.argv:
            report["answers"] = evaluate_answers(conn, golden, load("out_of_scope.jsonl"))
    (HERE / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "answers"}, indent=2))
    if "answers" in report:
        print(json.dumps({k: v for k, v in report["answers"].items() if k != "failures"}, indent=2))


if __name__ == "__main__":
    main()
