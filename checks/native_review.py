# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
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


def compute_review_summary(csv_path: str | Path, judge_jsonl: str | Path | None = None) -> dict:
    """Summarize completed native-speaker CSVs and optional human-vs-AI-judge agreement."""
    with Path(csv_path).open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    nat = [int(r["naturalness_ok"]) for r in rows if r.get("naturalness_ok", "").strip() in {"0", "1"}]
    gold = [int(r["gold_correct"]) for r in rows if r.get("gold_correct", "").strip() in {"0", "1"}]

    summary: dict = {
        "total_rows": len(rows),
        "naturalness_checked": len(nat),
        "naturalness_rate": round(sum(nat) / len(nat), 4) if nat else None,
        "gold_checked": len(gold),
        "gold_correct_rate": round(sum(gold) / len(gold), 4) if gold else None,
    }

    if judge_jsonl and Path(judge_jsonl).exists():
        j_map = {
            r["q_id"]: (1 if float(r["score"]) >= 0.5 else 0)
            for r in _load_jsonl(Path(judge_jsonl))
        }
        aligned_h, aligned_j = [], []
        for r in rows:
            val = r.get("gold_correct", "").strip()
            if val in {"0", "1"} and r["q_id"] in j_map:
                aligned_h.append(int(val))
                aligned_j.append(j_map[r["q_id"]])
        summary["agreement_n"] = len(aligned_h)
        summary["human_judge_kappa"] = cohens_kappa(aligned_h, aligned_j) if aligned_h else None
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Export native-speaker samples or score completed reviews.")
    parser.add_argument("--data-dir", default="data/dev")
    parser.add_argument("--output-dir", default="outputs/review")
    parser.add_argument("--per-language", type=int, default=10)
    parser.add_argument("--score-csv", default=None, help="Completed native review CSV to summarize")
    parser.add_argument("--judge-jsonl", default=None, help="Optional judge_scores.jsonl for kappa check")
    args = parser.parse_args()

    if args.score_csv:
        print(json.dumps(compute_review_summary(args.score_csv, args.judge_jsonl), indent=2))
        return

    files = export_native_samples(args.data_dir, args.output_dir, per_language=args.per_language)
    expert = export_expert_rubric_sample(args.data_dir, Path(args.output_dir) / "expert_rubric_sample.csv")
    print(f"Exported {len(files)} language CSVs and {expert}")


if __name__ == "__main__":
    main()
