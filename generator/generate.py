"""One-command deterministic dataset builder for IndicMemBench."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import yaml

from generator.dialogue import generate_sessions
from generator.questions import generate_questions
from generator.world import generate_world


CANARY = "indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215"


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"canary": CANARY, **row}, ensure_ascii=False, sort_keys=True) for row in rows]
    content = "\n".join(lines) + ("\n" if lines else "")
    path.write_bytes(content.encode("utf-8"))


_FORM_NAMES = {
    "en": "Indian English",
    "hi_deva": "Hindi in Devanagari script",
    "hi_latn": "Hindi in Roman (Latin) script",
    "hinglish": "Hinglish (Hindi-English code-mixing in Roman script)",
    "bn_beng": "Bengali in Bengali script",
    "bn_latn": "Bengali in Roman (Latin) script",
}


def writer_output_ok(text: str, fact: dict, form: str) -> bool:
    """An LLM rewrite is usable only if the answer value survives and the script is pure.

    The v1.0 test split had 58/169 gold values missing from the LLM-written text and Telugu or
    Devanagari letters inside Bengali-script turns; this check rejects such rewrites.
    """
    from checks.answerability import foreign_scripts
    from scoring.score import _any_term, _norm

    if not text.strip():
        return False
    if foreign_scripts(text, form):
        return False
    return _any_term([fact["value"], *fact.get("accept", [])], _norm(text))


def _make_llm_writer(model_family: str, model_id: str, stats: dict) -> object:
    from generator.llm_client import LLMClient

    client = LLMClient()

    def _rewrite(fact: dict, student_name: str, variant: str, form: str, default_text: str) -> str:
        form_name = _FORM_NAMES.get(form, form)
        base = (
            f"Rewrite this single school-conversation turn as natural spoken {form_name} "
            f"(no textbook stiffness). Keep the person reference '{variant}' and keep the exact phrase "
            f"'{fact['value']}' verbatim, in Latin letters, as people code-mix it in speech. "
            "Use no other script. Return only the single spoken turn.\n\n"
            f"Draft: {default_text}"
        )
        stats["llm_turns"] = stats.get("llm_turns", 0) + 1
        for attempt, temperature in enumerate((0.2, 0.0)):
            prompt = base if attempt == 0 else base + "\n\nThe previous rewrite dropped the phrase or mixed scripts. Try again."
            out = client.generate(model_family=model_family, model_id=model_id, prompt=prompt, temperature=temperature).strip()
            if writer_output_ok(out, fact, form):
                return out
        stats["template_fallbacks"] = stats.get("template_fallbacks", 0) + 1
        return default_text

    return _rewrite


def build_dataset(
    config_path: str | Path = "config/worlds.yaml",
    split: str = "dev",
    seed_override: int | None = None,
    num_worlds_override: int | None = None,
    output_dir_override: str | Path | None = None,
    mode: str = "template",
    models_config_path: str | Path = "config/models.yaml",
) -> Path:
    """Build worlds, sessions, questions, and consent JSONL files deterministically."""
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    models_cfg = yaml.safe_load(Path(models_config_path).read_text(encoding="utf-8"))
    split_cfg = cfg["splits"][split]

    base_seed = int(seed_override if seed_override is not None else split_cfg["seed"])
    num_worlds = int(num_worlds_override if num_worlds_override is not None else split_cfg["num_worlds"])
    out_dir = Path(output_dir_override if output_dir_override is not None else split_cfg["output_dir"])

    writer_meta = models_cfg["writers"].get(split, models_cfg["writers"]["dev"])
    writer_stats: dict = {}
    writer_fn = (
        _make_llm_writer(writer_meta["model_family"], writer_meta["model_id"], writer_stats)
        if mode == "llm"
        else None
    )

    diff = cfg["difficulty_levels"]
    worlds_rows: list[dict] = []
    sessions_rows: list[dict] = []
    questions_rows: list[dict] = []
    consent_rows: list[dict] = []

    # Each lever gets balanced marginals but its own independent shuffle, so levers are not confounded
    # (index-cycling made short history == short gap == no noise in every world).
    lever_names = ["history_length", "speech_noise", "speaker_confusion", "distractor_density", "gap"]
    lever_plan: dict[str, list] = {}
    for k, name in enumerate(lever_names):
        vals = [diff[name][i % len(diff[name])] for i in range(num_worlds)]
        random.Random(base_seed * 31 + k).shuffle(vals)
        lever_plan[name] = vals

    for i in range(num_worlds):
        bundle = generate_world(i, base_seed, cfg)
        world = bundle.world
        rng = random.Random(world["seed"] + 999)

        levels = {name: lever_plan[name][i] for name in lever_names}

        turns, fact_to_turns = generate_sessions(
            world=world,
            config=cfg,
            rng=rng,
            history_length=levels["history_length"],
            noise_level=levels["speech_noise"],
            speaker_confusion=levels["speaker_confusion"],
            distractor_density=levels["distractor_density"],
            writer_fn=writer_fn,
        )
        qs = generate_questions(
            world=world,
            turns=turns,
            fact_to_turns=fact_to_turns,
            config=cfg,
            rng=rng,
            levels=levels,
        )

        worlds_rows.append(world)
        sessions_rows.extend(turns)
        questions_rows.extend(qs)
        consent_rows.extend(bundle.consent_events)

    _write_jsonl(out_dir / "worlds.jsonl", worlds_rows)
    _write_jsonl(out_dir / "sessions.jsonl", sessions_rows)
    _write_jsonl(out_dir / "questions.jsonl", questions_rows)
    _write_jsonl(out_dir / "consent.jsonl", consent_rows)
    manifest = {
        "canary": "indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215",
        "split": split,
        "mode": mode,
        "seed": base_seed,
        "num_worlds": num_worlds,
        "writer": writer_meta if mode == "llm" else {"model_family": "template", "model_id": "deterministic"},
        "version": cfg.get("version"),
    }
    if mode == "llm":
        manifest["writer_stats"] = writer_stats
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Build IndicMemBench dataset split from seed.")
    parser.add_argument("--config", default="config/worlds.yaml", help="Path to worlds.yaml")
    parser.add_argument("--models-config", default="config/models.yaml", help="Path to models.yaml")
    parser.add_argument("--split", default="dev", choices=["pilot", "dev", "test"], help="Dataset split")
    parser.add_argument("--mode", default="template", choices=["template", "llm"], help="Dialogue generation mode")
    parser.add_argument("--seed", type=int, default=None, help="Optional seed override")
    parser.add_argument("--num-worlds", type=int, default=None, help="Optional world count override")
    parser.add_argument("--output-dir", default=None, help="Optional output directory override")
    args = parser.parse_args()

    out = build_dataset(
        config_path=args.config,
        split=args.split,
        seed_override=args.seed,
        num_worlds_override=args.num_worlds,
        output_dir_override=args.output_dir,
        mode=args.mode,
        models_config_path=args.models_config,
    )
    print(f"Generated {args.split} split ({args.mode}) in {out}")


if __name__ == "__main__":
    main()
