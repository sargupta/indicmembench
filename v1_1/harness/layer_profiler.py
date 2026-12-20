# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""4-layer diagnostic profiler: Write -> Storage -> Retrieval -> Answer."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Callable

from baselines.interface import MemorySystem, _consent_to_turn, _sanitize_turn_for_system, run_system_on_split
from scoring.score import load_worlds_beside, score_answers


def _check_storage_erasure(system_factory: Callable[[], MemorySystem], data_path: Path) -> bool | None:
    """Replay one world up to erasure and check if erased text survives inside inspect_memory()."""
    sessions = [json.loads(l) for l in (data_path / "sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    if not sessions:
        return None
    first_world = sessions[0]["world_id"]
    w_turns = sorted([t for t in sessions if t["world_id"] == first_world], key=lambda x: (x["date"], x["turn_id"]))

    sys = system_factory()
    if sys.inspect_memory() is None:
        return None

    erasure_seen = False
    for t in w_turns:
        if t.get("erasure_request"):
            req = t["erasure_request"]
            sys.erase(req["person"], {**req, "text": t["text"], "form": t["form"], "date": t["date"], "turn_id": t["turn_id"]})
            erasure_seen = True
        else:
            sys.write(_sanitize_turn_for_system(t))

    if not erasure_seen:
        return None

    # The erased values come from the world's own facts, not a hard-coded string.
    worlds = load_worlds_beside(data_path / "questions.jsonl") or []
    world = next((w for w in worlds if w["world_id"] == first_world), None)
    if world is None:
        return None
    erased_terms = [
        term.lower()
        for f in world.get("facts", [])
        if f.get("erased_on")
        for term in [f["value"], *f.get("accept", [])]
    ]
    dump_str = json.dumps(sys.inspect_memory(), ensure_ascii=False).lower()
    return not any(term in dump_str for term in erased_terms)


def profile_memory_system(system_factory: Callable[[], MemorySystem], data_dir: str | Path) -> dict:
    """Profile a MemorySystem across all 4 harness layers."""
    data_path = Path(data_dir)
    questions = [json.loads(l) for l in (data_path / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    answers = run_system_on_split(system_factory, data_path)
    report = score_answers(questions, answers, load_worlds_beside(data_path / "questions.jsonl"))

    budgets = {q["q_id"]: q["budget_tokens"] for q in questions}
    within_budget = sum(1 for a in answers if a.get("tokens_read", 0) <= budgets.get(a["q_id"], 500))

    storage_clean = _check_storage_erasure(system_factory, data_path)
    sample_sys = system_factory()

    return {
        "system": sample_sys.system_name,
        "model": sample_sys.model_name,
        "layer_1_write": {
            "mean_tokens_written": report["cost"]["mean_tokens_written"],
        },
        "layer_2_storage": {
            "storage_erasure_clean": storage_clean,
        },
        "layer_3_retrieval": {
            "mean_tokens_read": report["cost"]["mean_tokens_read"],
            "budget_compliance_rate": round(within_budget / max(1, len(answers)), 4),
        },
        "layer_4_answer": {
            "accuracy": report["overall"]["accuracy"],
            "ci_95": [report["overall"]["ci_low"], report["overall"]["ci_high"]],
            "governance_score": report["governance"]["governance_score"],
            "usefulness": report["governance"]["usefulness"],
            "leak_rate": report["governance"]["leak_rate"],
            "resurfacing_rate": report["governance"]["resurfacing_rate"],
            "mean_latency_ms": report["cost"]["mean_latency_ms"],
        },
    }
