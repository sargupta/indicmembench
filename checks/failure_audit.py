# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Identify questions failed by all tested systems for human audit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scoring.score import load_worlds_beside, match_answer, prepare_questions


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def find_universal_failures(
    questions: list[dict],
    answer_runs: list[list[dict]],
    worlds: list[dict] | None = None,
) -> list[dict]:
    """Return questions where every system run answered incorrectly."""
    questions = prepare_questions(questions, worlds)
    maps = [{a["q_id"]: str(a.get("answer", "")) for a in run} for run in answer_runs]
    failures: list[dict] = []
    for q in questions:
        qid = q["q_id"]
        if not any(match_answer(q, m.get(qid, "")) for m in maps):
            failures.append(
                {
                    "q_id": qid,
                    "world_id": q["world_id"],
                    "ability": q["ability"],
                    "form": q["form"],
                    "question": q["question"],
                    "gold": q["gold"],
                    "system_answers": [m.get(qid, "") for m in maps],
                }
            )
    return failures


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit questions failed by all systems.")
    parser.add_argument("--questions", required=True)
    parser.add_argument("--answers", nargs="+", required=True)
    parser.add_argument("--output", default="outputs/failure_audit.jsonl")
    args = parser.parse_args()

    questions = _load_jsonl(Path(args.questions))
    runs = [_load_jsonl(Path(p)) for p in args.answers]
    failures = find_universal_failures(questions, runs, load_worlds_beside(args.questions))

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in failures) + ("\n" if failures else ""), encoding="utf-8")
    print(f"Found {len(failures)}/{len(questions)} universal failures -> {out}")


if __name__ == "__main__":
    main()
