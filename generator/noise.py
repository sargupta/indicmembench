# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Deterministic speech-recognition noise and speaker confusion simulation."""

from __future__ import annotations

import random

_VALID_LEVELS = {"none", "asr_light", "asr_heavy"}

# Common ASR substitutions across English, romanised Indic, Devanagari, and Bengali
_ASR_CONFUSIONS: dict[str, list[str]] = {
    "nurse": ["nerse", "nurs"],
    "computer": ["compter", "computar"],
    "science": ["sience", "syence"],
    "scholarship": ["skolarship", "scolarship"],
    "61%": ["69%", "sixty one"],
    "95%": ["99%", "ninety five"],
    "python": ["pythn", "pithon"],
    "engineering": ["enginering", "injineering"],
    "medicine": ["medicin", "medisun"],
    "exam": ["exm", "egzam"],
    "library": ["librery", "laibrari"],
    "छात्रवृत्ति": ["छात्रवित्ति", "छात्रवृती"],
    "उपस्थिति": ["उपस्थिती", "उपस्थति"],
    "स्कूल": ["इस्कूल", "सकूल"],
    "বৃত্তির": ["বিত্তির", "বৃত্তি"],
    "হাজিরা": ["হাজেরা", "হাজির"],
    "স্কুলের": ["ইস্কুলের", "স্কুল"],
}


def apply_asr_noise(text: str, level: str, rng: random.Random, protect: list[str] | None = None) -> str:
    """Apply deterministic ASR-style character/token noise to text.

    Tokens that belong to any string in `protect` (the answer value and its aliases) are left
    intact, so a gold answer is never made unrecoverable by simulated noise.
    """
    if level not in _VALID_LEVELS:
        raise ValueError(f"Unknown ASR noise level '{level}'. Expected one of {sorted(_VALID_LEVELS)}.")
    if level == "none":
        return text

    rate = 0.06 if level == "asr_light" else 0.16
    tokens = text.split(" ")
    noisy_tokens: list[str] = []
    protected = {w.lower().strip(".,?!") for p in (protect or []) for w in p.split()}

    for tok in tokens:
        stripped = tok.rstrip(".,?!")
        punct = tok[len(stripped) :]
        lower = stripped.lower()
        roll = rng.random()  # draw for every token so protection does not shift later noise
        if any(lower == w or lower.startswith(w + "-") for w in protected):
            noisy_tokens.append(tok)
        elif roll < rate and stripped:
            if lower in _ASR_CONFUSIONS:
                noisy_tokens.append(rng.choice(_ASR_CONFUSIONS[lower]) + punct)
            elif len(stripped) > 4 and stripped.isalpha():
                idx = rng.randint(1, len(stripped) - 2)
                noisy_tokens.append(stripped[:idx] + stripped[idx + 1 :] + punct)
            else:
                noisy_tokens.append(tok)
        else:
            noisy_tokens.append(tok)

    return " ".join(noisy_tokens)


def apply_speaker_confusion(
    true_speaker_id: str,
    people: list[dict],
    confuse: bool,
    rng: random.Random,
) -> str:
    """Return speaker_heard, optionally attributing the turn to a wrong speaker."""
    if not confuse:
        return true_speaker_id
    others = [p["id"] for p in people if p["id"] != true_speaker_id]
    if not others:
        return true_speaker_id
    return rng.choice(others)
