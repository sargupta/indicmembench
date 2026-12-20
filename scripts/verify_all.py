# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""End-to-end offline flow verifier for IndicMemBench."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from checks.answerability import run_answerability_check
from checks.balance import run_balance_check
from checks.ceiling import run_ceiling_check
from checks.failure_audit import find_universal_failures
from checks.leakage import run_leakage_check
from checks.native_review import export_expert_rubric_sample, export_native_samples
from checks.power_analysis import run_power_analysis
from checks.shortcut_floor import run_shortcut_floor
from generator.generate import build_dataset
from scoring.inspect_task import build_inspect_samples
from scoring.score import compute_shortcut_gap, paired_world_comparison
from scripts.package_handover import create_handover_zip
from scripts.run_baselines import run_all_baselines


def verify_all_flows() -> dict:
    """Run every offline pipeline stage in a temporary directory and assert all gates pass."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        pilot_dir = build_dataset(split="pilot", num_worlds_override=5, output_dir_override=root / "pilot")
        dev_dir = build_dataset(split="dev", num_worlds_override=6, output_dir_override=root / "data" / "dev")
        test_dir = build_dataset(split="test", num_worlds_override=6, output_dir_override=root / "data" / "test")

        pilot_pa = run_power_analysis(pilot_dir)
        dev_ceiling = run_ceiling_check(dev_dir)
        dev_balance = run_balance_check(dev_dir)
        dev_floor = run_shortcut_floor(dev_dir)
        dev_answerable = run_answerability_check(dev_dir)
        leak_res = run_leakage_check(dev_dir=dev_dir, test_dir=test_dir, models_config="config/models.yaml")

        assert dev_ceiling["passed"], f"Ceiling failed: {dev_ceiling}"
        assert dev_balance["passed"], f"Balance failed: {dev_balance}"
        assert leak_res["passed"], f"Leakage failed: {leak_res}"
        assert dev_answerable["passed"], f"Answerability/script purity failed: {dev_answerable}"
        assert dev_floor["passed"], f"No-memory shortcut floor failed: {dev_floor['gaming_over_threshold']}"

        csvs = export_native_samples(dev_dir, root / "review", per_language=2)
        expert = export_expert_rubric_sample(dev_dir, root / "review" / "expert.csv", count=4)
        assert len(csvs) == 6 and expert.exists()

        baselines = run_all_baselines(dev_dir, root / "baselines", k=3)
        questions = [json.loads(l) for l in (dev_dir / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        kw_ans = [json.loads(l) for l in (root / "baselines" / "keyword_search_run1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        fc_ans = [json.loads(l) for l in (root / "baselines" / "full_context_run1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

        comp = paired_world_comparison(questions, fc_ans, kw_ans)
        gap = compute_shortcut_gap(baselines["full_context"], [baselines["keyword_search"]])
        failures = find_universal_failures(questions, [kw_ans, fc_ans])
        inspect_samples = build_inspect_samples(dev_dir)

        # Verify handover packaging
        (root / "scoring").mkdir(parents=True, exist_ok=True)
        (root / "scoring" / "score.py").write_text("# scorer", encoding="utf-8")
        zip_path = create_handover_zip(root_dir=root, output_dir=root / "handover")
        assert zip_path.exists()

        return {
            "status": "all_flows_passed",
            "pilot_tokens_per_student_year": pilot_pa["tokens_per_student_year"],
            "dev_ceiling_accuracy": dev_ceiling["accuracy"],
            "dev_balance_passed": dev_balance["passed"],
            "shortcut_floor_passed": dev_floor["passed"],
            "answerability_passed": dev_answerable["passed"],
            "shortcut_prior_warning": dev_floor["prior_warning"],
            "leakage_overlap": leak_res["text_overlap_count"],
            "inspect_samples": len(inspect_samples),
            "universal_failures": len(failures),
            "fc_vs_kw_delta": comp["mean_delta"],
            "shortcut_accuracy_gap": gap["accuracy_gap"],
        }


if __name__ == "__main__":
    print(json.dumps(verify_all_flows(), indent=2))
