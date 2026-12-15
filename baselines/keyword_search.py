# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Keyword-search shortcut baseline for IndicMemBench."""

from __future__ import annotations

import argparse
import re

from baselines.interface import MemorySystem, estimate_tokens, run_system_on_split


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


class KeywordSearchBaseline(MemorySystem):
    """Plain token-overlap keyword search over stored turns within the reading budget."""

    system_name = "keyword_search"
    model_name = "lexical"

    def __init__(self) -> None:
        self.turns: list[dict] = []
        self.tokens_written = 0

    def write(self, turn: dict) -> None:
        self.turns.append(turn)
        self.tokens_written += estimate_tokens(turn.get("text", ""))

    def erase(self, person: str, request: dict) -> None:
        # Naive keyword baseline does not track derived/erased facts
        return None

    def ask(
        self,
        question: str,
        asker: str,
        role: str,
        purpose: str,
        date: str,
        budget: int,
    ) -> dict:
        q_tokens = _tokenize(question)
        scored: list[tuple[int, dict]] = []
        for t in self.turns:
            if t["date"] > date:
                continue
            overlap = len(q_tokens.intersection(_tokenize(t.get("text", ""))))
            scored.append((overlap, t))

        scored.sort(key=lambda x: x[0], reverse=True)
        used = 0
        selected: list[str] = []
        for score, t in scored:
            if score == 0:
                continue
            toks = estimate_tokens(t["text"])
            if used + toks > budget:
                continue
            selected.append(t["text"])
            used += toks

        answer = selected[0] if selected else "UNKNOWN"
        return {
            "answer": answer,
            "tokens_read": used,
            "tokens_written": self.tokens_written,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run keyword_search baseline on IndicMemBench.")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run_system_on_split(KeywordSearchBaseline, args.data_dir, args.output)
    print(f"Wrote keyword_search answers to {args.output}")


if __name__ == "__main__":
    main()
