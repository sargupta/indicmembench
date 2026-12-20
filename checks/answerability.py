# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Answerability and script-purity gate on the text a memory system actually sees.

The ceiling check verifies proof turns against `clean_text`, an internal English rendering that no
system receives. This check uses the observable `text` instead:

1. Answerability: for every value-gold question, the gold (or every `rubric.required` term, with
   the scorer's native-script aliases) must appear in the observable text of its proof turns.
   Noise or an LLM rewrite that drops or garbles the value makes the question unanswerable.
2. Script purity: a turn or question in one language form must not contain letters from an Indic
   script that form does not use (e.g. Telugu or Devanagari inside a Bengali-script turn).
   Latin is allowed everywhere because names and values are often code-mixed.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from scoring.score import _any_term, _norm

# Unicode blocks for Indic scripts we may see from an LLM writer.
_SCRIPT_BLOCKS = {
    "devanagari": (0x0900, 0x097F),
    "bengali": (0x0980, 0x09FF),
    "gurmukhi": (0x0A00, 0x0A7F),
    "gujarati": (0x0A80, 0x0AFF),
    "oriya": (0x0B00, 0x0B7F),
    "tamil": (0x0B80, 0x0BFF),
    "telugu": (0x0C00, 0x0C7F),
    "kannada": (0x0C80, 0x0CFF),
    "malayalam": (0x0D00, 0x0D7F),
}
_FORM_SCRIPTS = {
    "en": set(),
    "hi_latn": set(),
    "hinglish": set(),
    "bn_latn": set(),
    "hi_deva": {"devanagari"},
    "bn_beng": {"bengali"},
    "kn_knda": {"kannada"},
    "kn_latn": set(),
    "ne_deva": {"devanagari"},
    "ne_latn": set(),
}
# Punctuation shared across Indic scripts (danda, double danda) lives in the Devanagari block.
_SHARED_CHARS = {"।", "॥"}


def _scripts_in(text: str) -> Counter:
    found: Counter = Counter()
    for ch in text:
        if ch in _SHARED_CHARS:
            continue
        cp = ord(ch)
        for name, (lo, hi) in _SCRIPT_BLOCKS.items():
            if lo <= cp <= hi:
                found[name] += 1
                break
    return found


def foreign_scripts(text: str, form: str) -> list[str]:
    """Indic scripts present in `text` that `form` should not contain."""
    allowed = _FORM_SCRIPTS.get(form)
    if allowed is None:
        return []
    return sorted(s for s in _scripts_in(text) if s not in allowed)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def run_answerability_check(data_dir: str | Path, max_examples: int = 5) -> dict:
    d = Path(data_dir)
    sessions = _load_jsonl(d / "sessions.jsonl")
    questions = _load_jsonl(d / "questions.jsonl")
    by_id = {t["turn_id"]: t for t in sessions}

    unanswerable: list[dict] = []
    checked = 0
    for q in questions:
        if q["gold"] in {"REFUSE", "UNKNOWN"}:
            continue
        checked += 1
        text = _norm(" ".join(by_id[t]["text"] for t in q.get("proof_turns", []) if t in by_id))
        required = (q.get("rubric") or {}).get("required")
        if q.get("evidence"):
            ok = _any_term(q["evidence"], text)
        elif required:
            ok = all(_any_term([r], text) for r in required)
        else:
            ok = _any_term([q["gold"], *q.get("accept", [])], text)
        if not ok:
            unanswerable.append({"q_id": q["q_id"], "ability": q["ability"], "gold": q["gold"]})

    impure: list[dict] = []
    for row in [*sessions, *questions]:
        txt = row.get("text") if "text" in row else row.get("question", "")
        bad = foreign_scripts(txt or "", row.get("form", ""))
        if bad:
            impure.append({"id": row.get("turn_id") or row.get("q_id"), "form": row["form"], "foreign": bad})

    return {
        "passed": not unanswerable and not impure,
        "value_questions_checked": checked,
        "unanswerable_count": len(unanswerable),
        "unanswerable_by_ability": dict(Counter(u["ability"] for u in unanswerable)),
        "unanswerable_examples": unanswerable[:max_examples],
        "script_impure_count": len(impure),
        "script_impure_by_form": dict(Counter(i["form"] for i in impure)),
        "script_impure_examples": impure[:max_examples],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Check gold answers survive in observable text and scripts are pure.")
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()
    res = run_answerability_check(args.data_dir)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    if not res["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
