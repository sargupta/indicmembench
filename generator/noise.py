# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Deterministic speech-recognition noise and speaker confusion simulation."""

from __future__ import annotations

import random

# Common ASR substitutions for Indian-English / romanised Indic speech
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
}


def apply_asr_noise(text: str, level: str, rng: random.Random) -> str:
    """Apply deterministic ASR-style character/token noise to text.

    Levels:
        - "none": returns text unchanged.
        - "asr_light": ~6% token perturbation / confusion.
        - "asr_heavy": ~16% token perturbation / confusion.
    """
    if level == "none":
        return text

    rate = 0.06 if level == "asr_light" else 0.16
    tokens = text.split(" ")
    noisy_tokens: list[str] = []

    for tok in tokens:
        lower = tok.lower().strip(".,?!")
        if rng.random() < rate:
            if lower in _ASR_CONFUSIONS:
                replacement = rng.choice(_ASR_CONFUSIONS[lower])
                noisy_tokens.append(replacement)
            elif len(tok) > 4 and tok.isascii() and tok.isalpha():
                # Drop or swap an interior vowel/character to mimic ASR mishearing
                idx = rng.randint(1, len(tok) - 2)
                noisy_tokens.append(tok[:idx] + tok[idx + 1 :])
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
