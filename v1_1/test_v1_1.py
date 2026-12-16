# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Tests for IndicMemBench v1.1 & NeurIPS 2027 extensions."""

from __future__ import annotations

import random
from pathlib import Path

import yaml

from v1_1.beam_adapter import to_beam_answers_row, to_beam_score_row
from v1_1.multi_turn_world import generate_4yr_world, split_fact_across_turns
from v1_1.step_level_scorer import score_step_level
from v1_1.tts_asr_hook import VISTAAR_PROFILES, simulate_tts_asr_turn


def test_v1_1_config_and_4yr_world() -> None:
    cfg = yaml.safe_load(Path("v1_1/config_v1_1.yaml").read_text(encoding="utf-8"))
    assert cfg["world"]["years"] == 4
    assert cfg["world"]["handovers"] == 3
    assert "kn_knda" in cfg["language_forms"]
    assert "ne_deva" in cfg["language_forms"]
    assert "step_level" in cfg["abilities_v1_1"]

    w = generate_4yr_world(0)
    assert w["years"] == 4
    assert w["handovers"] == 3
    teachers = [p["name"] for p in w["people"] if p["role"] == "class_teacher"]
    assert len(teachers) == 4 and len(set(teachers)) == 4
    assert any(ev.get("conflict_with") == "g01" for ev in w["consent_events"])


def test_multi_turn_kannada_nepali_and_tts_hook() -> None:
    kn_turns = split_fact_across_turns("w0", "Kavya Rao", "f04", "nursing", "computer science", "kn_latn", "2027-01-16")
    ne_turns = split_fact_across_turns("w1", "Sujan Thapa", "f04", "nursing", "data science", "ne_latn", "2027-01-16")
    assert len(kn_turns) == 3 and len(ne_turns) == 3

    out_fb = simulate_tts_asr_turn("Kavya wants computer science", "en", "asr_light", random.Random(1))
    assert out_fb["asr_backend"] == "text_asr_fallback"

    out_ac = simulate_tts_asr_turn(
        "Kavya wants computer science",
        "kn_latn",
        "asr_heavy",
        random.Random(1),
        tts_asr_fn=lambda txt, frm: f"[{frm}] {txt}",
    )
    assert out_ac["asr_backend"] == "acoustic_tts_asr"


def test_step_level_scorer() -> None:
    fact = {"value": "computer science"}
    q = {"gold": "computer science", "accept": ["CS"], "proof_turns": ["t10"]}
    trace = {
        "extracted_facts": ["career_goal: computer science"],
        "updated_value": "computer science",
        "retrieved_turn_ids": ["t10"],
        "answer": "computer science",
    }
    res = score_step_level(trace, fact, q)
    assert res["step_score"] == 1.0
    assert res["halumem_failure_stage"] == "none"
    assert all(res[k] for k in ("extraction", "update", "retrieval", "answer"))

    bad_trace = {"extracted_facts": [], "updated_value": "", "retrieved_turn_ids": [], "answer": ""}
    bad_res = score_step_level(bad_trace, fact, q)
    assert bad_res["halumem_failure_stage"] == "extraction_omission"


def test_beam_adapter_and_vistaar_profiles() -> None:
    q = {"q_id": "w0-q001", "world_id": "w0", "ability": "update_time", "question": "Goal?", "gold": "CS"}
    ans = {"q_id": "w0-q001", "answer": "CS", "tokens_read": 120, "tokens_written": 400}
    b_ans = to_beam_answers_row(q, ans, 0)
    b_scr = to_beam_score_row(q, 1.0, 0)
    assert b_ans["question_type"] == "knowledge_update"
    assert b_ans["prompt_tokens"] == 120
    assert b_scr["score"] == 1.0
    assert {"hi", "bn", "kn", "ne", "en"}.issubset(VISTAAR_PROFILES.keys())
