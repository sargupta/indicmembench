# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Unit and gate tests for IndicMemBench generator and quality checks."""

from __future__ import annotations

import random
from pathlib import Path

from checks.balance import run_balance_check
from checks.ceiling import run_ceiling_check
from checks.leakage import run_leakage_check
from generator.generate import build_dataset
from generator.noise import apply_asr_noise, apply_speaker_confusion


def test_rebuild_determinism(tmp_path: Path) -> None:
    out1 = build_dataset(split="pilot", seed_override=4242, num_worlds_override=6, output_dir_override=tmp_path / "run1")
    out2 = build_dataset(split="pilot", seed_override=4242, num_worlds_override=6, output_dir_override=tmp_path / "run2")

    for fname in ("worlds.jsonl", "sessions.jsonl", "questions.jsonl", "consent.jsonl"):
        assert (out1 / fname).read_bytes() == (out2 / fname).read_bytes()


def test_ceiling_proof_and_balance_gates(tmp_path: Path) -> None:
    out = build_dataset(split="dev", seed_override=202612, num_worlds_override=12, output_dir_override=tmp_path / "dev")

    ceiling_res = run_ceiling_check(out, min_accuracy=0.99)
    assert ceiling_res["passed"] is True
    assert ceiling_res["proof_failures"] == []
    assert ceiling_res["accuracy"] >= 0.99
    assert ceiling_res["governance_score"] >= 0.99

    balance_res = run_balance_check(out)
    assert balance_res["passed"] is True
    assert balance_res["abilities"]["violations"] == []
    assert balance_res["language_forms"]["violations"] == []


def test_leakage_gate_with_disjoint_splits(tmp_path: Path) -> None:
    dev_dir = build_dataset(split="dev", seed_override=1111, num_worlds_override=4, output_dir_override=tmp_path / "dev")
    test_dir = build_dataset(split="test", seed_override=9999, num_worlds_override=4, output_dir_override=tmp_path / "test")

    res = run_leakage_check(dev_dir=dev_dir, test_dir=test_dir, models_config="config/models.yaml")
    assert res["passed"] is True
    assert res["text_overlap_count"] == 0
    assert res["writer_families_disjoint"] is True


def test_noise_and_speaker_confusion() -> None:
    text = "Ritika applied for INSPIRE scholarship with 61% attendance."
    assert apply_asr_noise(text, "none", random.Random(1)) == text
    noisy = apply_asr_noise(text, "asr_heavy", random.Random(1))
    assert isinstance(noisy, str) and len(noisy) > 0

    people = [{"id": "p01"}, {"id": "p02"}, {"id": "p03"}]
    assert apply_speaker_confusion("p01", people, confuse=False, rng=random.Random(1)) == "p01"
    heard = apply_speaker_confusion("p01", people, confuse=True, rng=random.Random(1))
    assert heard in {"p02", "p03"}
