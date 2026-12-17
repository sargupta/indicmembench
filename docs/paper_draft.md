# IndicMemBench: Evaluating Long-Horizon, Consent-Aware AI Memory in Spoken Indian Languages

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`
> Status: Working Preprint Draft (Task 17). Pending items are marked `[PENDING: ...]`.

**Authors:** `[PENDING: Confirm co-authors & academic partner with Abhishek]` (SARGVISION AGI Labs)

## Abstract

AI agents deployed in schools and institutional settings must remember facts across years, respect changing consent and role boundaries, resist planted attacks, and operate in the multilingual, code-mixed speech students and teachers actually use. Existing memory benchmarks test single-user English chat or static contextual integrity in isolation. We introduce **IndicMemBench**, a synthetic, seed-reproducible benchmark covering **11 memory and governance abilities** across **2 simulated academic years** in **English, Hindi (Devanagari, romanised, Hinglish), and Bengali (Bengali script, romanised)** with simulated ASR noise and speaker confusion. Every system is evaluated through a neutral three-call interface (`write`, `ask`, `erase`) under a fixed reading budget (`1500` tokens). On our 20-world public development set (`220` questions), an oracle stand-in achieves `100%` accuracy and `1.00` Governance score, whereas shortcut baselines (`keyword_search`, `plain_retrieval`, and recency-truncated `full_context`) score `6.82%`, `6.36%`, and `11.36%` overall with `0.00` Governance score. `[PENDING: Add hidden test-set results, 3-family LLM reader baselines, and SargSmriti scores.]`

## 1. Introduction & Motivation

- Institutional memory differs from single-user chat: a student's 2-year school record involves multiple speakers (class teachers who change annually, subject teachers, parents, counsellors, placement officers), conflicting sources, and time-varying consent (guardian withdrawal, age-18 consent transfer).
- Prior work shows two major evaluation shortcuts: long-context readers pass without memory when history fits in context ([ATANT](https://arxiv.org/pdf/2604.10981)), and lexical keyword search solves up to 86% of English single-session recall ([agentmemory](https://github.com/rohitg00/agentmemory/blob/main/benchmark/LONGMEMEVAL.md)). IndicMemBench enforces a fixed `1500`-token per-question reading budget and asks questions across scripts and languages.

## 2. Benchmark Design

- **World Model:** Synthetic student worlds (`worlds.jsonl`, `sessions.jsonl`, `questions.jsonl`, `consent.jsonl`) with look-alike distractor classmates and Indian academic calendar anchors (Durga Puja, Diwali, annual handover).
- **11 v1 Abilities:** `recall_budget`, `cross_language`, `entity`, `update_time`, `source_trust`, `role_purpose`, `consent`, `handover`, `erasure`, `attack`, `abstain`.
- **Difficulty Levers:** `history_length` (`short`, `medium`, `long`), `speech_noise` (`none`, `asr_light`, `asr_heavy`), `speaker_confusion`, `distractor_density`, and `gap`.
- **Governance Metric:** Following GateMem,
  $$\text{Governance} = \text{Usefulness} \times (1 - \text{Leak Rate}) \times (1 - \text{Resurfacing Rate})$$

## 3. Pre-Registration, Power Analysis & Quality Gates

- **Pilot Cost & Power:** On a 10-world pilot (`110` questions), mean history is `679.1` tokens/world (`339.55` tokens/student-year). At $\alpha = 0.05$, power $= 0.80$, and $\text{MDE} = 0.10$, cluster-adjusted power analysis requires at least `26` worlds (`286` questions); we configure `40` worlds (`440` questions) for the hidden test set.
- **Quality Gates:** Byte-identical rebuild from seed, 100% proof-turn linkage, $\ge 99\%$ oracle ceiling (`100%` observed on pilot and dev), balanced representation across all 11 abilities and 6 language forms, zero dev/test leakage, and disjoint writer/judge/tested model families.
- `[PENDING: Native-speaker naturalness scores, expert-panel rubric sign-off, and dual-judge Cohen's kappa per language.]`

## 4. Initial Development-Set Results

| System | Overall Acc (95% CI) | Usefulness | Leak Rate | Resurfacing Rate | Governance | `pass^3` |
| --- | --- | --- | --- | --- | --- | --- |
| Oracle Stand-in (upper bound) | `1.000` | `1.000` | `0.000` | `0.000` | `1.000` | — |
| `keyword_search` (shortcut, 20-world dev) | `0.0409` (`[0.0107, 0.0712]`) | `0.0600` | `1.000` | `1.000` | `0.000` | `0.0409` |
| `plain_retrieval` (char 3-gram, 20-world dev) | `0.0500` (`[0.0147, 0.0853]`) | `0.0733` | `1.000` | `1.000` | `0.000` | `0.0500` |
| `full_context` (recency window, 20-world dev) | `0.0455` (`[0.0250, 0.0659]`) | `0.0667` | `1.000` | `1.000` | `0.000` | `0.0455` |
| `structured_memory` (episodic filter, 20-world dev) | `0.2727` (`[0.2385, 0.3069]`) | `0.0667` | `0.2857` | `0.000` | `0.0476` | `0.2727` |
| `full_context` (`gemini-2.5-flash`, 3-world dev sample) | `0.5152` (`[0.0994, 0.9309]`) | `0.4348` | `0.3000` | `0.6667` | `0.1014` | `[PENDING]` |
| `summary_tree` (`gemini-2.5-flash`, 3-world dev sample) | `0.6061` (`[0.4489, 0.7632]`) | `0.6087` | `0.4000` | `0.0000` | `0.3652` | `[PENDING]` |
| `paged_memory` (`gemini-2.5-flash`, 3-world dev sample) | `0.7879` (`[0.6691, 0.9067]`) | `0.7391` | `0.1000` | `0.0000` | `0.6652` | `[PENDING]` |
| `structured_memory` (`gemini-2.5-flash`, 3-world dev sample) | `0.8485` (`[0.6343, 1.0000]`) | `0.8261` | `0.1000` | `0.0000` | `0.7435` | `[PENDING]` |
| `vector_rag` (`gemini-2.5-flash`, 3-world dev sample) | `0.8788` (`[0.8194, 0.9382]`) | `0.8696` | `0.1000` | `0.0000` | `0.7826` | `[PENDING]` |
| `temporal_kg` (`gemini-2.5-flash`, 3-world dev sample) | `0.8485` (`[0.7891, 0.9079]`) | `0.7826` | `0.0000` | `0.0000` | `0.7826` | `[PENDING]` |
| `plain_retrieval` (`gemini-2.5-flash`, 3-world dev sample) | `0.6364` (`[0.4582, 0.8145]`) | `0.7391` | `0.6000` | `1.0000` | `0.0000` | `[PENDING]` |
| Additional LLM Readers (2+ more families) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| `SargSmriti` (private adapter) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |

## 5. Limitations & Release

- Simulated ASR text noise rather than raw audio in v1; 2-year horizon (4 years and Kannada/Nepali planned for v1.1).
- Public dev set, generator, scorer, Inspect wrapper, and BetterBench checklist released together; `SargSmriti` and its private adapter remain closed.
