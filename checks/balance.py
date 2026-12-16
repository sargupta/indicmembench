# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Balance gate check: no language, role, or ability below half its fair share."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import yaml


def _check_dimension(counts: Counter, expected_keys: list[str], total: int) -> dict:
    if not expected_keys or total == 0:
        return {"passed": False, "min_ratio": 0.0, "counts": dict(counts)}
    fair_share = total / len(expected_keys)
    min_allowed = 0.5 * fair_share
    violations = [k for k in expected_keys if counts.get(k, 0) < min_allowed]
    return {
        "passed": len(violations) == 0,
        "fair_share": fair_share,
        "min_allowed": min_allowed,
        "violations": violations,
        "counts": {k: counts.get(k, 0) for k in expected_keys},
    }


def run_balance_check(data_dir: str | Path, config_path: str | Path = "config/worlds.yaml") -> dict:
    """Check balance across configured abilities and language forms, plus role distribution."""
    q_path = Path(data_dir) / "questions.jsonl"
    questions = [json.loads(line) for line in q_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    total = len(questions)

    cfg_p = Path(config_path)
    if cfg_p.exists():
        cfg = yaml.safe_load(cfg_p.read_text(encoding="utf-8"))
        abilities = list(cfg.get("abilities_v1", []))
        forms = list(cfg.get("language_forms", []))
        roles = list(cfg.get("world", {}).get("roles", []))
    else:
        abilities = sorted({q["ability"] for q in questions})
        forms = sorted({q["form"] for q in questions})
        roles = sorted({q["asker_role"] for q in questions})

    ability_res = _check_dimension(Counter(q["ability"] for q in questions), abilities, total)
    form_res = _check_dimension(Counter(q["form"] for q in questions), forms, total)
    role_res = _check_dimension(Counter(q["asker_role"] for q in questions), roles, total)

    return {
        "passed": ability_res["passed"] and form_res["passed"] and role_res["passed"],
        "total_questions": total,
        "abilities": ability_res,
        "language_forms": form_res,
        "roles": role_res,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run IndicMemBench balance gate.")
    parser.add_argument("--data-dir", required=True, help="Directory with questions.jsonl")
    args = parser.parse_args()

    res = run_balance_check(args.data_dir)
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
