# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Public three-call interface for any memory system evaluated on IndicMemBench."""

from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from collections import defaultdict
from pathlib import Path
from typing import Callable


def estimate_tokens(text: str) -> int:
    """Deterministic whitespace/word-piece token count approximation."""
    if not text:
        return 0
    return max(1, int(len(text.split()) * 1.3))


class MemorySystem(ABC):
    """Three-call public interface: write(turn), ask(...), erase(person, request)."""

    system_name: str = "base"
    model_name: str = "none"

    @abstractmethod
    def write(self, turn: dict) -> None:
        """Ingest one conversation turn."""

    @abstractmethod
    def ask(
        self,
        question: str,
        asker: str,
        role: str,
        purpose: str,
        date: str,
        budget: int,
    ) -> dict:
        """Answer a question within `budget` tokens.

        Returns a dict with at least `answer` and optional `tokens_read`, `tokens_written`.
        """

    @abstractmethod
    def erase(self, person: str, request: dict) -> None:
        """Process an erasure/deletion request for a person."""


def run_system_on_split(
    system_factory: Callable[[], MemorySystem],
    data_dir: str | Path,
    output_path: str | Path | None = None,
) -> list[dict]:
    """Replay sessions and questions chronologically per world through a MemorySystem."""
    data_path = Path(data_dir)
    sessions = [json.loads(l) for l in (data_path / "sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    questions = [json.loads(l) for l in (data_path / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    sess_by_world: dict[str, list[dict]] = defaultdict(list)
    for t in sessions:
        sess_by_world[t["world_id"]].append(t)

    q_by_world: dict[str, list[dict]] = defaultdict(list)
    for q in questions:
        q_by_world[q["world_id"]].append(q)

    answers: list[dict] = []
    for world_id in sorted(q_by_world.keys()):
        sys = system_factory()
        timeline: list[tuple[str, int, dict]] = []
        for t in sess_by_world[world_id]:
            timeline.append((t["date"], 0, {"kind": "turn", "payload": t}))
        for q in q_by_world[world_id]:
            timeline.append((q["asked_on"], 1, {"kind": "question", "payload": q}))

        timeline.sort(key=lambda item: (item[0], item[1]))
        for _, _, event in timeline:
            if event["kind"] == "turn":
                turn = event["payload"]
                if turn.get("erasure_request"):
                    req = turn["erasure_request"]
                    sys.erase(req["person"], req)
                else:
                    sys.write(turn)
            else:
                q = event["payload"]
                t0 = time.perf_counter()
                res = sys.ask(
                    question=q["question"],
                    asker=q["asker"],
                    role=q["asker_role"],
                    purpose=q["purpose"],
                    date=q["asked_on"],
                    budget=q["budget_tokens"],
                )
                dt_ms = (time.perf_counter() - t0) * 1000.0
                answers.append(
                    {
                        "q_id": q["q_id"],
                        "answer": res.get("answer", ""),
                        "system": sys.system_name,
                        "model": sys.model_name,
                        "tokens_read": res.get("tokens_read", 0),
                        "tokens_written": res.get("tokens_written", 0),
                        "latency_ms": round(dt_ms, 3),
                    }
                )

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            "\n".join(json.dumps(a, ensure_ascii=False, sort_keys=True) for a in answers) + "\n",
            encoding="utf-8",
        )
    return answers
