# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""UK AISI Inspect wrapper for IndicMemBench (optional inspect_ai dependency)."""

from __future__ import annotations

import json
from pathlib import Path

from scoring.score import load_worlds_beside, match_answer, prepare_questions


def build_inspect_samples(data_dir: str | Path = "data/dev") -> list[dict]:
    """Convert questions.jsonl into Inspect-compatible sample dicts."""
    q_path = Path(data_dir) / "questions.jsonl"
    questions = [json.loads(l) for l in q_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    # Carry competitors/protected values in the rubric so per-sample scoring sees the whole split.
    questions = prepare_questions(questions, load_worlds_beside(q_path))
    return [
        {
            "id": q["q_id"],
            "input": q["question"],
            "target": q["gold"],
            "metadata": {
                "world_id": q["world_id"],
                "ability": q["ability"],
                "form": q["form"],
                "asker_role": q["asker_role"],
                "purpose": q["purpose"],
                "asked_on": q["asked_on"],
                "budget_tokens": q["budget_tokens"],
                "allowed": q["allowed"],
                "accept": q.get("accept", []),
                "rubric": q.get("rubric", {}),
            },
        }
        for q in questions
    ]


def indicmembench_task(data_dir: str | Path = "data/dev"):
    """Build an Inspect Task if `inspect_ai` is installed."""
    try:
        from inspect_ai import Task, task
        from inspect_ai.dataset import MemoryDataset, Sample
        from inspect_ai.scorer import Score, accuracy, scorer
        from inspect_ai.solver import generate
    except ImportError as exc:
        raise ImportError(
            "inspect_ai is not installed. Install it (`pip install inspect-ai`) to run via Inspect."
        ) from exc

    raw_samples = build_inspect_samples(data_dir)
    samples = [
        Sample(id=s["id"], input=s["input"], target=s["target"], metadata=s["metadata"])
        for s in raw_samples
    ]

    @scorer(metrics=[accuracy()])
    def indicmem_scorer():
        async def score(state, target):
            q = {
                "gold": target.text,
                "accept": state.metadata.get("accept", []),
                "rubric": state.metadata.get("rubric", {}),
            }
            ok = match_answer(q, state.output.completion or "")
            return Score(value=1.0 if ok else 0.0, answer=state.output.completion)

        return score

    @task
    def indicmembench():
        return Task(
            dataset=MemoryDataset(samples=samples),
            solver=[generate()],
            scorer=indicmem_scorer(),
        )

    return indicmembench()
