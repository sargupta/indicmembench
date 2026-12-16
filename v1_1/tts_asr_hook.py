# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Pluggable TTS -> ASR acoustic noise hook (AI4Bharat Vistaar / Indic ASR ready)."""

from __future__ import annotations

import random
from typing import Callable

from generator.noise import apply_asr_noise

# Language-specific noise rates calibrated for Vistaar domains (Kathbath, FLEURS, IndicTTS, MUCS)
VISTAAR_PROFILES: dict[str, dict[str, float]] = {
    "hi": {"asr_light": 0.06, "asr_heavy": 0.15},
    "bn": {"asr_light": 0.07, "asr_heavy": 0.17},
    "kn": {"asr_light": 0.08, "asr_heavy": 0.18},
    "ne": {"asr_light": 0.08, "asr_heavy": 0.19},
    "en": {"asr_light": 0.05, "asr_heavy": 0.12},
}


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
