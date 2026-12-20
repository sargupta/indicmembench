# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Dataset-design regression tests: answers must depend on memory, not on the question template."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from baselines.interface import erasure_targets
from checks.answerability import foreign_scripts, run_answerability_check
from generator.generate import build_dataset


def _load(d: Path, name: str) -> list[dict]:
    return [json.loads(l) for l in (d / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def _build(tmp_path: Path, n: int = 40) -> Path:
    return build_dataset(split="dev", seed_override=31337, num_worlds_override=n, output_dir_override=tmp_path / "dev")


def test_counterfactual_golds_vary_within_ability(tmp_path: Path) -> None:
    qs = _load(_build(tmp_path), "questions.jsonl")
    for ability in ("role_purpose", "erasure", "abstain", "consent", "attack"):
        golds = Counter(q["gold"] in {"REFUSE", "UNKNOWN"} for q in qs if q["ability"] == ability)
        # Both outcomes appear, and neither is near-certain.
        assert golds[True] and golds[False], (ability, golds)
        assert max(golds.values()) / sum(golds.values()) <= 0.8, (ability, golds)


def test_value_pools_are_not_guessable(tmp_path: Path) -> None:
    qs = _load(_build(tmp_path), "questions.jsonl")
    for ability in ("recall_budget", "update_time", "source_trust"):
        golds = Counter(q["gold"] for q in qs if q["ability"] == ability)
        assert golds.most_common(1)[0][1] / sum(golds.values()) <= 0.25, (ability, golds.most_common(3))


def test_difficulty_levers_are_not_confounded(tmp_path: Path) -> None:
    worlds_levels = {q["world_id"]: q["levels"] for q in _load(_build(tmp_path), "questions.jsonl")}
    combos = Counter((lv["history_length"], lv["gap"], lv["speech_noise"]) for lv in worlds_levels.values())
    # Index cycling produced exactly 3 combinations (short/short/none, ...); independent shuffles give many.
    assert len(combos) >= 8, combos


def test_dev_and_test_worlds_with_same_index_differ(tmp_path: Path) -> None:
    dev = _load(build_dataset(split="dev", num_worlds_override=8, output_dir_override=tmp_path / "d"), "worlds.jsonl")
    test = _load(build_dataset(split="test", num_worlds_override=8, output_dir_override=tmp_path / "t"), "worlds.jsonl")
    same = sum(
        [f["value"] for f in a["facts"]] == [f["value"] for f in b["facts"]] for a, b in zip(dev, test)
    )
    assert same == 0


def test_generated_split_is_answerable_and_script_pure(tmp_path: Path) -> None:
    res = run_answerability_check(_build(tmp_path, n=12))
    assert res["passed"], res


def test_foreign_script_detection() -> None:
    # The LLM-written test split contained Telugu and Devanagari inside a Bengali-script turn.
    assert foreign_scripts("শোনেন, কबीर নేషనల్ স্কলারশিপ", "bn_beng") == ["devanagari", "telugu"]
    assert foreign_scripts("শোনেন, কবীর (Kapoor) স্কলারশিপ।", "bn_beng") == []
    assert foreign_scripts("Kabir ne apply kiya", "hi_latn") == []


def test_generic_erasure_matcher_hits_item_not_name() -> None:
    records = [
        "Recorded a uniform violation warning for Aarav K. Rao.",
        "Term summary note for Aarav K. Rao: includes earlier uniform violation warning.",
        "Aarav K. Rao applied for the Medha Bursary this term.",
        "In our chat today, Aarav K. Rao said they want to pursue economics.",
        "Checked the official attendance register: Aarav K. Rao is currently at 61%.",
        "Please keep on file that Aarav K. Rao has dust allergy.",
    ]
    req = "Kripya Aarav K. Rao ke record se woh uniform violation warning wali entry mita dijiye."
    assert erasure_targets(req, records) == [True, True, False, False, False, False]


def test_llm_writer_rejects_dropped_values_and_mixed_scripts() -> None:
    from generator.generate import writer_output_ok

    fact = {"value": "Medha Bursary", "accept": ["Medha Bursary"]}
    assert writer_output_ok("শুনুন, কবীর এই টার্মে Medha Bursary-র জন্য আবেদন করেছে।", fact, "bn_beng")
    # Value translated away / dropped
    assert not writer_output_ok("শুনুন, কবীর এই টার্মে একটা বৃত্তির জন্য আবেদন করেছে।", fact, "bn_beng")
    # Telugu and Devanagari letters inside a Bengali-script turn
    assert not writer_output_ok("শুনুন, কबीर Medha Bursary నేషనల్ জন্য আবেদন করেছে।", fact, "bn_beng")


def test_llm_mode_falls_back_to_template_and_records_it(tmp_path: Path, monkeypatch) -> None:
    import generator.llm_client as llm

    calls = {"n": 0}

    def fake_generate(self, model_family, model_id, prompt, system="", temperature=0.0, max_tokens=512):
        calls["n"] += 1
        return "garbled turn without the value"  # always invalid -> template fallback

    monkeypatch.setattr(llm.LLMClient, "generate", fake_generate)
    out = build_dataset(split="test", mode="llm", num_worlds_override=2, output_dir_override=tmp_path / "t")
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    stats = manifest["writer_stats"]
    assert stats["llm_turns"] > 0 and stats["template_fallbacks"] == stats["llm_turns"]
    assert calls["n"] == 2 * stats["llm_turns"]  # one retry per turn
    assert run_answerability_check(out)["passed"]
