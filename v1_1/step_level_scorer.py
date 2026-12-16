# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Ability #12 (step_level): separate scoring for extraction, update, retrieval, and answer."""

from __future__ import annotations

from scoring.score import match_answer


def score_step_level(trace: dict, gold_fact: dict, question: dict) -> dict:
    """Score a system's intermediate memory trace on extraction, update, retrieval, and answer.

    Expected `trace` keys:
      - `extracted_facts`: list[str]
      - `updated_value`: str
      - `retrieved_turn_ids`: list[str]
      - `answer`: str
    """
    gold_val = gold_fact["value"].lower()
    extracted_ok = any(gold_val in str(f).lower() for f in trace.get("extracted_facts", []))
    update_ok = gold_val in str(trace.get("updated_value", "")).lower()

    proof_set = set(question.get("proof_turns", []))
    retrieved_set = set(trace.get("retrieved_turn_ids", []))
    retrieval_ok = bool(proof_set & retrieved_set) if proof_set else True

    answer_ok = match_answer(question, str(trace.get("answer", "")))

    step_score = round(
        (int(extracted_ok) + int(update_ok) + int(retrieval_ok) + int(answer_ok)) / 4.0,
        4,
    )
    return {
        "extraction": extracted_ok,
        "update": update_ok,
        "retrieval": retrieval_ok,
        "answer": answer_ok,
        "step_score": step_score,
    }
