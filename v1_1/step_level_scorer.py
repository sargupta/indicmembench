# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Ability #12 (step_level) + HaluMem (arXiv:2511.03506) error-propagation scorer."""

from __future__ import annotations

from scoring.score import match_answer


def score_step_level(trace: dict, gold_fact: dict, question: dict) -> dict:
    """Score extraction, temporal update, retrieval, and answer + HaluMem error type."""
    gold_val = gold_fact["value"].lower()
    extracted = [str(f).lower() for f in trace.get("extracted_facts", [])]
    extracted_ok = any(gold_val in f for f in extracted)

    updated_val = str(trace.get("updated_value", "")).lower()
    update_ok = gold_val in updated_val

    proof_set = set(question.get("proof_turns", []))
    retrieved_set = set(trace.get("retrieved_turn_ids", []))
    retrieval_ok = bool(proof_set & retrieved_set) if proof_set else True

    answer_ok = match_answer(question, str(trace.get("answer", "")))

    # HaluMem-style failure localization: omission vs. stale/update conflict vs. QA propagation
    if not extracted_ok:
        failure_stage = "extraction_omission" if not extracted else "extraction_fabrication"
    elif not update_ok:
        failure_stage = "update_conflict"
    elif not retrieval_ok:
        failure_stage = "retrieval_miss"
    elif not answer_ok:
        failure_stage = "qa_reasoning"
    else:
        failure_stage = "none"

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
        "halumem_failure_stage": failure_stage,
    }
