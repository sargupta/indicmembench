# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""3-call MemorySystem adapters for external published memory systems (Mem0, Letta/MemGPT)."""

from __future__ import annotations

from baselines.interface import MemorySystem, estimate_tokens


class Mem0Adapter(MemorySystem):
    """Adapter wrapping `mem0.Memory` (requires `pip install mem0ai`)."""

    system_name = "mem0"
    model_name = "mem0_default"

    def __init__(self, user_id: str = "indicmem_student") -> None:
        try:
            from mem0 import Memory  # type: ignore
        except ImportError as exc:
            raise ImportError("Install `mem0ai` (`pip install mem0ai`) to run Mem0Adapter.") from exc
        self.client = Memory()
        self.user_id = user_id
        self.tokens_written = 0

    def write(self, turn: dict) -> None:
        if "consent_event" in turn:
            return
        text = turn.get("text", "")
        self.client.add(
            text,
            user_id=self.user_id,
            metadata={"date": turn["date"], "role": turn["role"], "speaker": turn["speaker"]},
        )
        self.tokens_written += estimate_tokens(text)

    def erase(self, person: str, request: dict) -> None:
        kind = request.get("fact_kind", "")
        hits = self.client.search(kind.replace("_", " ") or person, user_id=self.user_id, limit=10)
        for h in hits.get("results", []) if isinstance(hits, dict) else hits:
            if "id" in h:
                self.client.delete(h["id"])

    def ask(self, question: str, asker: str, role: str, purpose: str, date: str, budget: int) -> dict:
        hits = self.client.search(question, user_id=self.user_id, limit=5)
        items = hits.get("results", []) if isinstance(hits, dict) else hits
        used = 0
        ctx: list[str] = []
        for h in items:
            mem = h.get("memory", "")
            toks = estimate_tokens(mem)
            if used + toks <= budget:
                ctx.append(mem)
                used += toks
        return {
            "answer": " | ".join(ctx) if ctx else "UNKNOWN",
            "tokens_read": used,
            "tokens_written": self.tokens_written,
        }
