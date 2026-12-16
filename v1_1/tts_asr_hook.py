# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Pluggable TTS -> ASR acoustic noise hook (AI4Bharat Vistaar / Indic ASR ready)."""

from __future__ import annotations

import random
from typing import Callable

from generator.noise import apply_asr_noise


def simulate_tts_asr_turn(
    text: str,
    form: str,
    noise_level: str,
    rng: random.Random,
    tts_asr_fn: Callable[[str, str], str] | None = None,
) -> dict:
    """Run text through an acoustic TTS->ASR pipeline if provided, else deterministic text ASR."""
    if tts_asr_fn is not None:
        transcribed = tts_asr_fn(text, form)
        backend = "acoustic_tts_asr"
    else:
        transcribed = apply_asr_noise(text, noise_level, rng)
        backend = "text_asr_fallback"

    return {
        "clean_text": text,
        "text": transcribed,
        "form": form,
        "noise": noise_level,
        "asr_backend": backend,
    }
