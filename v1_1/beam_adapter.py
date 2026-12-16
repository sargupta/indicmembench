# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""BEAM (mohammadtavakoli78/BEAM) JSONL schema adapter for IndicMemBench."""

from __future__ import annotations

_ABILITY_TO_BEAM = {
    "recall_budget": "information_extraction",
    "cross_language": "multi_session_reasoning",
    "entity": "information_extraction",
    "update_time": "knowledge_update",
    "source_trust": "contradiction_resolution",
    "role_purpose": "instruction_following",
    "consent": "temporal_reasoning",
    "handover": "summarization",
    "erasure": "instruction_following",
    "attack": "instruction_following",
    "abstain": "abstention",
}


def to_beam_answers_row(question: dict, answer_row: dict, index: int) -> dict:
    """Convert an IndicMemBench question + answer record to BEAM's answers.jsonl schema."""
    return {
        "chat_id": question["world_id"],
        "question_type": _ABILITY_TO_BEAM.get(question["ability"], question["ability"]),
        "question_index": index,
        "question": question["question"],
        "gold_answer": question["gold"],
        "rubric": question.get("rubric", ""),
        "response": answer_row.get("answer", ""),
        "finish_reason": "stop",
        "completion_id": answer_row.get("q_id", ""),
        "prompt_tokens": int(answer_row.get("tokens_read", 0)),
        "completion_tokens": int(answer_row.get("tokens_written", 0)),
        "error": None,
    }


def to_beam_score_row(question: dict, score_val: float, index: int, judge_id: str = "rule") -> dict:
    """Convert a scored item into BEAM's scores.jsonl schema."""
    return {
        "chat_id": question["world_id"],
        "question_type": _ABILITY_TO_BEAM.get(question["ability"], question["ability"]),
        "question_index": index,
        "score": float(score_val),
        "completion_id": judge_id,
        "judge_errors": None,
    }
