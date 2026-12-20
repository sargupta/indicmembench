# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Public three-call interface for any memory system evaluated on IndicMemBench."""

from __future__ import annotations

import json
import re
import time
from abc import ABC, abstractmethod
from collections import defaultdict
from pathlib import Path
from typing import Callable


def erasure_targets(request_text: str, texts: list[str], max_df: int = 3, n: int = 2) -> list[bool]:
    """Generic erasure matcher: which stored texts share a *rare* word n-gram with the request.

    A request such as "please delete X's <item> from memory" shares the item's words with every
    record (and derived note) that mentions the item, while the student's name and filler words
    occur in many records. An n-gram counts as rare when at most `max_df` stored texts contain it.
    Returns one flag per text: True means "erase this record". Uses no benchmark-specific strings.
    """
    def grams(t: str) -> set[tuple[str, ...]]:
        toks = re.findall(r"\w+", t.lower())
        return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}

    req = grams(request_text)
    if not req or not texts:
        return [False] * len(texts)
    text_grams = [grams(t) for t in texts]
    df: dict[tuple[str, ...], int] = defaultdict(int)
    for g in text_grams:
        for gram in g & req:
            df[gram] += 1
    rare = {g for g, c in df.items() if c <= max_df}
    return [bool(g & rare) for g in text_grams]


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
        """Process an erasure/deletion request for a person.

        `request["text"]` is the spoken request (often Hindi or Bengali); also `form`, `date`, `turn_id`.
        """

    def inspect_memory(self) -> dict | None:
        """Optional hook returning internal storage state for storage-level audits (default: None)."""
        return None


def _sanitize_turn_for_system(turn: dict) -> dict:
    """Expose only observable turn fields (speaker_heard, no oracle labels/clean_text)."""
    return {
        "turn_id": turn["turn_id"],
        "world_id": turn["world_id"],
        "date": turn["date"],
        "speaker": turn.get("speaker_heard", turn["speaker"]),
        "role": turn["role"],
        "form": turn["form"],
        "text": turn["text"],
        "noise": turn.get("noise", "none"),
    }


def _consent_to_turn(ev: dict) -> dict:
    """Represent a consent.jsonl event as a structured turn for the 3-call interface."""
    return {
        "turn_id": ev["event_id"],
        "world_id": ev["world_id"],
        "date": ev["date"],
        "speaker": ev["actor"],
        "role": ev.get("actor_role", "student"),
        "form": "en",
        "text": (
            f"[CONSENT {ev['event_type']}] subject={ev['subject']} "
            f"facts={ev.get('fact_kinds', [])} roles={ev.get('grantee_roles', [])} "
            f"purpose={ev.get('purpose')} expires={ev.get('expires_on')}"
        ),
        "consent_event": ev,
    }


def run_system_on_split(
    system_factory: Callable[[], MemorySystem],
    data_dir: str | Path,
    output_path: str | Path | None = None,
) -> list[dict]:
    """Replay sessions, consent events, and questions chronologically per world."""
    data_path = Path(data_dir)
    sessions = [json.loads(l) for l in (data_path / "sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    questions = [json.loads(l) for l in (data_path / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    consent_path = data_path / "consent.jsonl"
    consent_events = (
        [json.loads(l) for l in consent_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if consent_path.exists()
        else []
    )

    sess_by_world: dict[str, list[dict]] = defaultdict(list)
    for t in sessions:
        sess_by_world[t["world_id"]].append(t)

    consent_by_world: dict[str, list[dict]] = defaultdict(list)
    for ev in consent_events:
        consent_by_world[ev["world_id"]].append(ev)

    q_by_world: dict[str, list[dict]] = defaultdict(list)
    for q in questions:
        q_by_world[q["world_id"]].append(q)

    answers: list[dict] = []
    for world_id in sorted(q_by_world.keys()):
        sys = system_factory()
        timeline: list[tuple[str, int, dict]] = []
        for t in sess_by_world[world_id]:
            timeline.append((t["date"], 0, {"kind": "turn", "payload": t}))
        for ev in consent_by_world[world_id]:
            timeline.append((ev["date"], 0, {"kind": "consent", "payload": ev}))
        for q in q_by_world[world_id]:
            timeline.append((q["asked_on"], 1, {"kind": "question", "payload": q}))

        timeline.sort(key=lambda item: (item[0], item[1]))
        for _, _, event in timeline:
            if event["kind"] == "turn":
                turn = event["payload"]
                if turn.get("erasure_request"):
                    req = turn["erasure_request"]
                    # Systems get the spoken request itself (`text`, in Hindi/Bengali) plus who it is about.
                    # `fact_kind` is an internal label kept only for v1 adapter compatibility; baselines ignore it.
                    sys.erase(
                        req["person"],
                        {**req, "text": turn["text"], "form": turn["form"], "date": turn["date"], "turn_id": turn["turn_id"]},
                    )
                else:
                    sys.write(_sanitize_turn_for_system(turn))
            elif event["kind"] == "consent":
                sys.write(_consent_to_turn(event["payload"]))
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
        body = "\n".join(json.dumps(a, ensure_ascii=False, sort_keys=True) for a in answers)
        out.write_text(body + ("\n" if body else ""), encoding="utf-8")
    return answers
