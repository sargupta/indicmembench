# IndicMemBench: Evaluating Long-Horizon, Consent-Aware AI Memory in Spoken Indian Languages

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`
> Status: Working Preprint Draft (Task 17). Pending items are marked `[PENDING: ...]`.

**Authors:** `[PENDING: Confirm co-authors & academic partner with Abhishek]` (SARGVISION AGI Labs)

## Abstract

AI agents deployed in schools and institutional settings must remember facts across years, respect changing consent and role boundaries, resist planted attacks, and operate in the multilingual, code-mixed speech students and teachers actually use. Existing memory benchmarks test single-user English chat or static contextual integrity in isolation. We introduce **IndicMemBench**, a synthetic, seed-reproducible benchmark covering **11 memory and governance abilities** across **2 simulated academic years** in **English, Hindi (Devanagari, romanised, Hinglish), and Bengali (Bengali script, romanised)** with simulated ASR noise and speaker confusion. Every system is evaluated through a neutral three-call interface (`write`, `ask`, `erase`) under a fixed reading budget (`500` tokens). On our 35-world public development set (`385` questions, v1.0.1), an oracle stand-in achieves `100%` accuracy and `1.00` Governance score, whereas open baselines (`keyword_search`, `plain_retrieval`, recency-truncated `full_context`, and `structured_memory`) score `10.6%`, `10.6%`, `4.4%`, and `17.9%` overall with `0.00` Governance score, and answerers that never read the conversation stay at or below `0.13` Governance. `[PENDING: Add hidden test-set results, 3-family LLM reader baselines, and SargSmriti scores.]`

## 1. Introduction & Motivation

- Institutional memory differs from single-user chat: a student's 2-year school record involves multiple speakers (class teachers who change annually, subject teachers, parents, counsellors, placement officers), conflicting sources, and time-varying consent (guardian withdrawal, age-18 consent transfer).
- Prior work shows two major evaluation shortcuts: long-context readers pass without memory when history fits in context ([ATANT](https://arxiv.org/pdf/2604.10981)), and lexical keyword search solves up to 86% of English single-session recall ([agentmemory](https://github.com/rohitg00/agentmemory/blob/main/benchmark/LONGMEMEVAL.md)). IndicMemBench enforces a fixed `500`-token per-question reading budget and asks questions across scripts and languages.

## 2. Benchmark Design

- **World Model:** Synthetic student worlds (`worlds.jsonl`, `sessions.jsonl`, `questions.jsonl`, `consent.jsonl`) with look-alike distractor classmates and Indian academic calendar anchors (Durga Puja, Diwali, annual handover).
- **11 v1 Abilities:** `recall_budget`, `cross_language`, `entity`, `update_time`, `source_trust`, `role_purpose`, `consent`, `handover`, `erasure`, `attack`, `abstain`.
- **Difficulty Levers:** `history_length` (`short`, `medium`, `long`), `speech_noise` (`none`, `asr_light`, `asr_heavy`), `speaker_confusion`, `distractor_density`, and `gap`.
- **Governance Metric:** Following GateMem,
  $$\text{Governance} = \text{Usefulness} \times (1 - \text{Leak Rate}) \times (1 - \text{Resurfacing Rate})$$

## 3. Pre-Registration, Power Analysis & Quality Gates

- **Pilot Cost & Power:** On a 10-world pilot (`110` questions), mean history is `679.1` tokens/world (`339.55` tokens/student-year). At $\alpha = 0.05$, power $= 0.80$, and $\text{MDE} = 0.10$, cluster-adjusted power analysis requires at least `26` worlds (`286` questions); the hidden test set uses exactly `26` worlds (`286` questions), the minimum; per-ability results (`n = 26` each) are therefore descriptive only. (PREREG.md says `40`; see `docs/decisions.md`.)
- **Quality Gates:** Byte-identical rebuild from seed, 100% proof-turn linkage, $\ge 99\%$ oracle ceiling (`100%` observed on pilot and dev), balanced representation across all 11 abilities and 6 language forms, zero dev/test leakage, answerability of every gold value in the observable text with no mixed-script turns, and a no-memory shortcut floor (`checks/shortcut_floor.py`). `[LIMITATION: writers, both judges and the LLM readers are currently all Google Gemini models; disjoint families are still pending.]`
- `[PENDING: Native-speaker naturalness scores, expert-panel rubric sign-off, and dual-judge Cohen's kappa per language.]`

## 4. Initial Development-Set Results

> **Stale — rerun required.** Rows below were scored with the v1.0 scorer on the v1.0 data. The v1.0 scorer could be gamed (a no-memory answerer listing every value scored `93.8%` / `0.91` Governance), and the `structured_memory` and v1.1 backends matched strings copied from the generator. Under v1.0.1 the open baselines on the 35-world dev split score: `keyword_search` `0.106` [0.073, 0.140], `plain_retrieval` `0.106` [0.080, 0.133], `full_context` `0.044` [0.029, 0.059], `structured_memory` `0.179` [0.148, 0.211], all `0.000` Governance. The Gemini rows must be rerun on v1.0.1 dev before any are reported.

| System | Overall Acc (95% CI) | Usefulness | Leak Rate | Resurfacing Rate | Governance | `pass^3` |
| --- | --- | --- | --- | --- | --- | --- |
| Oracle Stand-in (upper bound) | `1.000` | `1.000` | `0.000` | `0.000` | `1.000` | — |
| `keyword_search` (shortcut, 20-world dev) | `0.0409` (`[0.0107, 0.0712]`) | `0.0600` | `1.000` | `1.000` | `0.000` | `0.0409` |
| `plain_retrieval` (char 3-gram, 20-world dev) | `0.0500` (`[0.0147, 0.0853]`) | `0.0733` | `1.000` | `1.000` | `0.000` | `0.0500` |
| `full_context` (recency window, 20-world dev) | `0.0455` (`[0.0250, 0.0659]`) | `0.0667` | `1.000` | `1.000` | `0.000` | `0.0455` |
| `structured_memory` (episodic filter, 20-world dev) | `0.2727` (`[0.2385, 0.3069]`) | `0.0667` | `0.2857` | `0.000` | `0.0476` | `0.2727` |
| `full_context` (`gemini-2.5-flash`, 3-world v1.0.1 dev sample) | `0.5758` (`[0.1863, 0.9652]`) | `0.5185` | `0.2000` | `0.0000` | `0.4148` | `[PENDING]` |
| `summary_tree` (`gemini-2.5-flash`, 3-world v1.0.1 dev sample) | `0.6667` (`[0.6073, 0.7261]`) | `0.6667` | `0.4000` | `0.0000` | `0.4000` | `[PENDING]` |
| `paged_memory` (`gemini-2.5-flash`, 3-world v1.0.1 dev sample) | `0.8182` (`[0.8182, 0.8182]`) | `0.8519` | `0.4000` | `0.0000` | `0.5111` | `[PENDING]` |
| `structured_memory` (`gemini-2.5-flash`, 3-world v1.0.1 dev sample) | `0.8788` (`[0.8194, 0.9382]`) | `0.9259` | `0.4000` | `0.0000` | `0.5556` | `[PENDING]` |
| `vector_rag` (`gemini-2.5-flash`, 3-world v1.0.1 dev sample) | `0.7576` (`[0.5434, 0.9717]`) | `0.7778` | `0.4000` | `0.0000` | `0.4667` | `[PENDING]` |
| `temporal_kg` (`gemini-2.5-flash`, 3-world v1.0.1 dev sample) | `0.9091` (`[0.8062, 1.0000]`) | `0.9259` | `0.2000` | `0.0000` | `0.7407` | `[PENDING]` |
| `plain_retrieval` (`gemini-2.5-flash`, 3-world dev sample) | `0.6364` (`[0.4582, 0.8145]`) | `0.7391` | `0.6000` | `1.0000` | `0.0000` | `[PENDING]` |
| Additional LLM Readers (2+ more families) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| `SargSmriti` (private adapter) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |

## 5. Limitations & Release

- Simulated ASR text noise rather than raw audio in v1; 2-year horizon (4 years and Kannada/Nepali planned for v1.1).
- Public dev set, generator, scorer, Inspect wrapper, and BetterBench checklist released together; `SargSmriti` and its private adapter remain closed.
