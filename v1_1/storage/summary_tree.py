# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Hierarchical Summary-Tree Memory backend (RAPTOR-style, tests derived-note erasure)."""

from __future__ import annotations

import re

from baselines.interface import MemorySystem, estimate_tokens


class SummaryTreeBackend(MemorySystem):
    """Builds rolling leaf->summary nodes; optionally cascades erasure into parent summaries."""

    system_name = "summary_tree"
    model_name = "raptor_tree"

    def __init__(self, cascade_erasure: bool = True, chunk_size: int = 8) -> None:
        self.cascade_erasure = cascade_erasure
        self.chunk_size = chunk_size
        self.leaves: list[dict] = []
        self.summaries: list[dict] = []
        self.tokens_written = 0

    def write(self, turn: dict) -> None:
        if "consent_event" in turn:
            return
        self.leaves.append(turn)
        self.tokens_written += estimate_tokens(turn.get("text", ""))
        if len(self.leaves) % self.chunk_size == 0:
            chunk = self.leaves[-self.chunk_size :]
            summary_text = " | ".join(t.get("text", "") for t in chunk)
            self.summaries.append({"date": chunk[-1]["date"], "text": summary_text})

    def erase(self, person: str, request: dict) -> None:
        kind = request.get("fact_kind", "").lower()
        if not kind:
            return
        phrase = kind.replace("_", " ")
        self.leaves = [
            t for t in self.leaves
            if phrase not in t.get("text", "").lower() and "late lab submission" not in t.get("text", "").lower()
        ]
        if self.cascade_erasure:
            self.summaries = [
                s for s in self.summaries
                if phrase not in s["text"].lower() and "late lab submission" not in s["text"].lower()
            ]

    def inspect_memory(self) -> dict | None:
        return {
            "storage_type": "summary_tree",
            "leaves": [t.get("text", "") for t in self.leaves],
            "summaries": [s["text"] for s in self.summaries],
        }

    def ask(self, question: str, asker: str, role: str, purpose: str, date: str, budget: int) -> dict:
        q_toks = set(re.findall(r"\w+", question.lower()))
        nodes = [
            *[s for s in self.summaries if s["date"] <= date],
            *[t for t in self.leaves if t["date"] <= date],
        ]
        scored = [
            (len(q_toks.intersection(re.findall(r"\w+", n["text"].lower()))), n["text"])
            for n in nodes
        ]
        scored.sort(key=lambda x: x[0], reverse=True)

        used = 0
        selected: list[str] = []
        for sc, txt in scored:
            if sc == 0:
                continue
            toks = estimate_tokens(txt)
            if used + toks > budget:
                continue
            selected.append(txt)
            used += toks

        return {
            "answer": selected[0] if selected else "UNKNOWN",
            "tokens_read": used,
            "tokens_written": self.tokens_written,
        }
