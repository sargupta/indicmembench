# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Cluster-adjusted power analysis and pilot token-cost estimator for IndicMemBench."""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from scipy.stats import norm

from baselines.interface import estimate_tokens


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def run_power_analysis(
    data_dir: str | Path,
    min_detectable_diff: float = 0.10,
    alpha: float = 0.05,
    power: float = 0.80,
    assumed_cluster_sd: float = 0.18,
    years_per_world: int = 2,
) -> dict:
    """Estimate tokens per student-year and required number of worlds for target power."""
    p = Path(data_dir)
    sessions = _load_jsonl(p / "sessions.jsonl")
    questions = _load_jsonl(p / "questions.jsonl")

    tokens_by_world: dict[str, int] = defaultdict(int)
    for t in sessions:
        tokens_by_world[t["world_id"]] += estimate_tokens(t.get("text", ""))

    q_by_world: dict[str, int] = defaultdict(int)
    for q in questions:
        q_by_world[q["world_id"]] += 1

    num_pilot_worlds = max(1, len(tokens_by_world))
    mean_tokens_per_world = sum(tokens_by_world.values()) / num_pilot_worlds
    tokens_per_student_year = mean_tokens_per_world / max(1, years_per_world)
    mean_questions_per_world = sum(q_by_world.values()) / max(1, len(q_by_world))

    z_alpha = float(norm.ppf(1.0 - alpha / 2.0))
    z_beta = float(norm.ppf(power))
    required_worlds = math.ceil(((z_alpha + z_beta) * assumed_cluster_sd / min_detectable_diff) ** 2)

    return {
        "pilot_worlds": num_pilot_worlds,
        "mean_tokens_per_world": round(mean_tokens_per_world, 2),
        "tokens_per_student_year": round(tokens_per_student_year, 2),
        "mean_questions_per_world": round(mean_questions_per_world, 2),
        "min_detectable_diff": min_detectable_diff,
        "alpha": alpha,
        "power": power,
        "recommended_num_worlds": required_worlds,
        "recommended_total_questions": int(round(required_worlds * mean_questions_per_world)),
        "pass3_question_evals": int(round(required_worlds * mean_questions_per_world * 3)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run pilot power analysis and token cost estimate.")
    parser.add_argument("--data-dir", required=True, help="Pilot data directory")
    parser.add_argument("--mde", type=float, default=0.10, help="Minimum detectable accuracy difference")
    parser.add_argument("--power", type=float, default=0.80, help="Target statistical power")
    args = parser.parse_args()

    res = run_power_analysis(args.data_dir, min_detectable_diff=args.mde, power=args.power)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
