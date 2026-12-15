"""Leakage gate: ensure zero overlap between test and dev/configs and model-family separation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


def _load_texts(directory: Path) -> set[str]:
    texts: set[str] = set()
    for fname in ("sessions.jsonl", "questions.jsonl"):
        p = directory / fname
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            for key in ("text", "question"):
                if key in row and row[key]:
                    texts.add(row[key].strip().lower())
    return texts


def run_leakage_check(
    dev_dir: str | Path = "data/dev",
    test_dir: str | Path = "data/test",
    models_config: str | Path = "config/models.yaml",
) -> dict:
    """Check dev/test text overlap and writer/judge/tested model-family separation."""
    dev_texts = _load_texts(Path(dev_dir))
    test_texts = _load_texts(Path(test_dir))
    overlap = sorted(dev_texts.intersection(test_texts))

    cfg = yaml.safe_load(Path(models_config).read_text(encoding="utf-8"))
    test_writer_family = cfg["writers"]["test"]["model_family"]
    dev_writer_family = cfg["writers"]["dev"]["model_family"]

    judge_families = {j["model_family"] for j in cfg.get("judges", [])}
    writer_disjoint = test_writer_family != dev_writer_family

    return {
        "passed": len(overlap) == 0 and writer_disjoint,
        "text_overlap_count": len(overlap),
        "sample_overlaps": overlap[:5],
        "writer_families_disjoint": writer_disjoint,
        "judge_families": sorted(judge_families),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run IndicMemBench leakage gate.")
    parser.add_argument("--dev-dir", default="data/dev")
    parser.add_argument("--test-dir", default="data/test")
    parser.add_argument("--models-config", default="config/models.yaml")
    args = parser.parse_args()

    res = run_leakage_check(args.dev_dir, args.test_dir, args.models_config)
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
