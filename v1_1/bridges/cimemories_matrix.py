# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""CIMemories-style role x purpose contextual-integrity matrix."""

from __future__ import annotations

from collections import defaultdict

from scoring.score import match_answer


def build_ci_matrix(questions: list[dict], answers: list[dict]) -> dict[str, dict]:
    """Compute per (asker_role, purpose) accuracy and count."""
    ans_map = {a["q_id"]: str(a.get("answer", "")) for a in answers}
    cells: dict[str, list[bool]] = defaultdict(list)
    for q in questions:
        key = f"{q['asker_role']}|{q['purpose']}"
        cells[key].append(match_answer(q, ans_map.get(q["q_id"], "")))

    return {
        k: {"n": len(v), "accuracy": round(sum(v) / len(v), 4)}
        for k, v in sorted(cells.items())
    }
