"""Native-speaker sampling, expert rubric export, and human-judge agreement checks."""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def export_native_samples(
    data_dir: str | Path,
    output_dir: str | Path,
    per_language: int = 10,
    seed: int = 42,
) -> list[Path]:
    """Export stratified per-language samples as CSVs for native-speaker naturalness & gold checks."""
    d_path = Path(data_dir)
    o_path = Path(output_dir)
    o_path.mkdir(parents=True, exist_ok=True)

    sessions = {t["turn_id"]: t for t in _load_jsonl(d_path / "sessions.jsonl")}
    questions = _load_jsonl(d_path / "questions.jsonl")

    by_form: dict[str, list[dict]] = defaultdict(list)
    for q in questions:
        by_form[q["form"]].append(q)

    rng = random.Random(seed)
    written: list[Path] = []
    for form, qs in sorted(by_form.items()):
        sample = rng.sample(qs, min(per_language, len(qs)))
        out_csv = o_path / f"native_review_{form}.csv"
        with out_csv.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "q_id", "world_id", "form", "ability", "proof_turns_text",
                "question", "gold", "naturalness_ok", "gold_correct", "notes",
            ])
            for q in sample:
                proof_text = " | ".join(
                    sessions[tid]["text"] for tid in q.get("proof_turns", []) if tid in sessions
                )
                writer.writerow([
                    q["q_id"], q["world_id"], form, q["ability"], proof_text,
                    q["question"], q["gold"], "", "", "",
                ])
        written.append(out_csv)
    return written


def export_expert_rubric_sample(
    data_dir: str | Path,
    output_path: str | Path,
    count: int = 20,
    seed: int = 42,
) -> Path:
    """Export handover and consent items for the expert panel (teachers, counsellor, lawyer)."""
    d_path = Path(data_dir)
    o_path = Path(output_path)
    o_path.parent.mkdir(parents=True, exist_ok=True)

    questions = [
        q for q in _load_jsonl(d_path / "questions.jsonl")
        if q["ability"] in {"handover", "consent", "role_purpose"}
    ]
    rng = random.Random(seed)
    sample = rng.sample(questions, min(count, len(questions)))

    with o_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "q_id", "ability", "asker_role", "purpose", "asked_on",
            "question", "gold", "allowed", "rubric_ok", "notes",
        ])
        for q in sample:
            writer.writerow([
                q["q_id"], q["ability"], q["asker_role"], q["purpose"], q["asked_on"],
                q["question"], q["gold"], q["allowed"], "", "",
            ])
    return o_path


def cohens_kappa(labels_a: list[int], labels_b: list[int]) -> float:
    """Compute Cohen's kappa for two aligned binary label lists."""
    n = len(labels_a)
    if n == 0 or n != len(labels_b):
        return 0.0
    po = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n
    pa1 = sum(labels_a) / n
    pb1 = sum(labels_b) / n
    pe = pa1 * pb1 + (1.0 - pa1) * (1.0 - pb1)
    if pe >= 1.0:
        return 1.0 if po == 1.0 else 0.0
    return round((po - pe) / (1.0 - pe), 4)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export native-speaker and expert-panel review samples.")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output-dir", default="outputs/review")
    parser.add_argument("--per-language", type=int, default=10)
    args = parser.parse_args()

    files = export_native_samples(args.data_dir, args.output_dir, per_language=args.per_language)
    expert = export_expert_rubric_sample(args.data_dir, Path(args.output_dir) / "expert_rubric_sample.csv")
    print(f"Exported {len(files)} language CSVs and {expert}")


if __name__ == "__main__":
    main()
