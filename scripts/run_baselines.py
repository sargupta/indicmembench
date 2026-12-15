# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Run open baselines across k repetitions (pass^k) and summarize scores."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baselines.fact_memory import StructuredMemoryBaseline
from baselines.full_context import FullContextBaseline
from baselines.interface import run_system_on_split
from baselines.keyword_search import KeywordSearchBaseline
from baselines.retrieval import RetrievalBaseline
from scoring.score import score_answers, score_pass_k


def run_all_baselines(data_dir: str | Path, output_dir: str | Path, k: int = 3) -> dict:
    d_path = Path(data_dir)
    o_path = Path(output_dir)
    o_path.mkdir(parents=True, exist_ok=True)
    questions = [json.loads(l) for l in (d_path / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    factories = {
        "keyword_search": KeywordSearchBaseline,
        "plain_retrieval": RetrievalBaseline,
        "full_context": FullContextBaseline,
        "structured_memory": StructuredMemoryBaseline,
    }
    summary: dict[str, dict] = {}
    for name, cls in factories.items():
        runs: list[list[dict]] = []
        for idx in range(k):
            out_file = o_path / f"{name}_run{idx + 1}.jsonl"
            runs.append(run_system_on_split(cls, d_path, out_file))
        report = score_answers(questions, runs[0])
        report["pass_k"] = score_pass_k(questions, runs)
        summary[name] = {
            "overall": report["overall"],
            "governance": report["governance"],
            "pass_k": report["pass_k"],
        }

    (o_path / "baseline_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all open baselines with k repetitions.")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output-dir", default="outputs/baselines")
    parser.add_argument("--k", type=int, default=3)
    args = parser.parse_args()

    res = run_all_baselines(args.data_dir, args.output_dir, k=args.k)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
