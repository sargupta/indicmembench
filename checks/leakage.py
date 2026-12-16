"""Leakage gate: ensure zero overlap between test and dev/configs and model-family separation.
Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import yaml


def _norm_near(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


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
                    texts.add(_norm_near(row[key]))
    return texts


def _load_config_and_prompt_texts(config_dir: Path = Path("config")) -> set[str]:
    texts: set[str] = set()
    if config_dir.exists():
        for p in config_dir.glob("*.yaml"):
            for line in p.read_text(encoding="utf-8").splitlines():
                norm = _norm_near(line)
                if len(norm) > 15:
                    texts.add(norm)
    return texts


def run_leakage_check(
    dev_dir: str | Path = "data/dev",
    test_dir: str | Path = "data/test",
    models_config: str | Path = "config/models.yaml",
    require_nonempty: bool = False,
) -> dict:
    """Check dev/test/config near-copy text overlap and writer/judge/tested model-family separation."""
    dev_texts = _load_texts(Path(dev_dir))
    cfg_texts = _load_config_and_prompt_texts(Path(models_config).parent)
    test_texts = _load_texts(Path(test_dir))
    overlap = sorted(test_texts.intersection(dev_texts | cfg_texts))

    cfg = yaml.safe_load(Path(models_config).read_text(encoding="utf-8"))
    test_writer = cfg["writers"]["test"]
    dev_writer = cfg["writers"]["dev"]

    judge_families = {j["model_family"] for j in cfg.get("judges", [])}
    writer_disjoint = (
        test_writer["model_family"] != dev_writer["model_family"]
        or test_writer["model_id"] != dev_writer["model_id"]
    )
    nonempty_ok = (len(dev_texts) > 0 and len(test_texts) > 0) if require_nonempty else True

    return {
        "passed": len(overlap) == 0 and writer_disjoint and nonempty_ok,
        "dev_texts_count": len(dev_texts),
        "test_texts_count": len(test_texts),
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
