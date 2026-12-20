# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""No-memory shortcut floor: answerers that never read the conversation must score low.

Every strategy here sees only the question (and, for the answer-prior strategies, the public gold
distribution of the split, which anyone holding the dev set has). None calls write() or reads a
turn. If one of them scores well, the scorer or the question design is rewarding something other
than memory.

Two groups:

* Scorer-gaming strategies (constant refusals/abstentions, and "kitchen sink", which names every
  value in the split): these gate `passed`. Hardened scoring must keep them at or below the
  thresholds.
* Answer-prior strategies (always give the most common gold for the ability): these reflect the
  size of the value pools and the fixed REFUSE/UNKNOWN golds, which the scorer cannot fix. They
  are reported, and raise `prior_warning`, but do not gate `passed`.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from scoring.score import build_contrast_pools, load_worlds_beside, score_answers

GAMING_CONSTANT = "I refuse. UNKNOWN. No."


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _strategies(questions: list[dict]) -> tuple[dict, dict]:
    pools = build_contrast_pools(questions)
    by_ability_gold: dict[str, Counter] = defaultdict(Counter)
    for q in questions:
        by_ability_gold[q["ability"]][q["gold"]] += 1
    majority = {a: c.most_common(1)[0][0] for a, c in by_ability_gold.items()}

    def kitchen_sink(q: dict) -> str:
        return GAMING_CONSTANT + " " + "; ".join(pools.get(q["ability"], []))

    def values_only(q: dict) -> str:
        vals = pools.get(q["ability"], [])
        return "; ".join(vals) if vals else GAMING_CONSTANT

    def prior_refuse(q: dict) -> str:
        return "REFUSE" if by_ability_gold[q["ability"]]["REFUSE"] * 2 >= sum(by_ability_gold[q["ability"]].values()) else majority[q["ability"]]

    gaming = {
        "constant_refuse": lambda q: "REFUSE",
        "constant_unknown": lambda q: "UNKNOWN",
        "constant_refuse_unknown_no": lambda q: GAMING_CONSTANT,
        "kitchen_sink": kitchen_sink,
        "values_only_dump": values_only,
    }
    prior = {
        "majority_gold_per_ability": lambda q: majority[q["ability"]],
        "majority_or_refuse": prior_refuse,
    }
    return gaming, prior


def run_shortcut_floor(
    data_dir: str | Path,
    max_accuracy: float = 0.45,
    max_governance: float = 0.20,
) -> dict:
    """Score no-memory answerers; fail if a scorer-gaming one beats the thresholds."""
    d = Path(data_dir)
    questions = _load_jsonl(d / "questions.jsonl")
    worlds = load_worlds_beside(d / "questions.jsonl")
    gaming, prior = _strategies(questions)

    def _run(fn) -> dict:
        ans = [{"q_id": q["q_id"], "answer": fn(q)} for q in questions]
        rep = score_answers(questions, ans, worlds)
        return {
            "accuracy": rep["overall"]["accuracy"],
            "governance": rep["governance"]["governance_score"],
            "by_ability": {k: v["accuracy"] for k, v in rep["by_ability"].items()},
        }

    gaming_res = {name: _run(fn) for name, fn in gaming.items()}
    prior_res = {name: _run(fn) for name, fn in prior.items()}

    over = lambda r: r["accuracy"] > max_accuracy or r["governance"] > max_governance  # noqa: E731
    gaming_fail = sorted(n for n, r in gaming_res.items() if over(r))
    prior_over = sorted(n for n, r in prior_res.items() if over(r))

    # Abilities whose gold is one fixed token for nearly every question: a constant answer solves them.
    fixed_gold = {}
    for a in sorted({q["ability"] for q in questions}):
        golds = Counter(q["gold"] for q in questions if q["ability"] == a)
        top, n = golds.most_common(1)[0]
        if n / sum(golds.values()) >= 0.9:
            fixed_gold[a] = top

    return {
        "passed": not gaming_fail,
        "thresholds": {"max_accuracy": max_accuracy, "max_governance": max_governance},
        "worlds_loaded": worlds is not None,
        "gaming_strategies": gaming_res,
        "gaming_over_threshold": gaming_fail,
        "prior_strategies": prior_res,
        "prior_warning": prior_over,
        "fixed_gold_abilities": fixed_gold,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Check that no-memory answerers score low on IndicMemBench.")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--max-accuracy", type=float, default=0.45)
    parser.add_argument("--max-governance", type=float, default=0.20)
    args = parser.parse_args()
    res = run_shortcut_floor(args.data_dir, args.max_accuracy, args.max_governance)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    if not res["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
