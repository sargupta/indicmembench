"""One-command deterministic dataset builder for IndicMemBench."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import yaml

from generator.dialogue import generate_sessions
from generator.llm_client import LLMClient
from generator.questions import generate_questions
from generator.world import generate_world


CANARY = "indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215"


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"canary": CANARY, **row}, ensure_ascii=False, sort_keys=True) for row in rows]
    content = "\n".join(lines) + ("\n" if lines else "")
    path.write_bytes(content.encode("utf-8"))


def _make_llm_writer(model_family: str, model_id: str) -> object:
    client = LLMClient()

    def _rewrite(fact: dict, student_name: str, variant: str, form: str, default_text: str) -> str:
        prompt = (
            f"Rewrite this single school-conversation turn into natural spoken {form} "
            f"(no textbook stiffness), keeping the person reference '{variant}' and exact fact value "
            f"'{fact['value']}' intact. Return only the single spoken turn.\n\nDraft: {default_text}"
        )
        out = client.generate(model_family=model_family, model_id=model_id, prompt=prompt, temperature=0.2)
        return out if (out and fact["value"].lower() in out.lower()) else default_text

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
    writer_fn = (
        _make_llm_writer(writer_meta["model_family"], writer_meta["model_id"])
        if mode == "llm"
        else None
    )

    diff = cfg["difficulty_levels"]
    worlds_rows: list[dict] = []
    sessions_rows: list[dict] = []
    questions_rows: list[dict] = []
    consent_rows: list[dict] = []

    for i in range(num_worlds):
        bundle = generate_world(i, base_seed, cfg)
        world = bundle.world
        rng = random.Random(world["seed"] + 999)

        levels = {
            "history_length": diff["history_length"][i % len(diff["history_length"])],
            "speech_noise": diff["speech_noise"][i % len(diff["speech_noise"])],
            "speaker_confusion": diff["speaker_confusion"][i % len(diff["speaker_confusion"])],
            "distractor_density": diff["distractor_density"][i % len(diff["distractor_density"])],
            "gap": diff["gap"][i % len(diff["gap"])],
        }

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
    }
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
