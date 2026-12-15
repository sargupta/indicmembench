# IndicMemBench Data Card (v1)

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`

## Dataset Summary

**IndicMemBench** is a synthetic benchmark evaluating long-horizon, multi-person, consent-aware AI memory in Indian school settings across **English, Hindi, and Bengali** (including Devanagari, Bengali script, romanised forms, Hinglish code-mixing, and simulated ASR speech-recognition noise).

- **Version:** 1.0.0 (2 simulated academic years per student world)
- **Data type:** 100% synthetic JSONL (`worlds.jsonl`, `sessions.jsonl`, `questions.jsonl`, `consent.jsonl`)
- **Real-person data:** None. All names, schools, and events are synthetic.

## Files & Schema

| File | Granularity | Key Fields |
| --- | --- | --- |
| `worlds.jsonl` | 1 line per student world | `world_id`, `seed`, `student`, `people`, `facts` |
| `sessions.jsonl` | 1 line per conversation turn | `turn_id`, `world_id`, `date`, `speaker`, `speaker_heard`, `role`, `form`, `text`, `clean_text`, `facts_stated`, `noise`, `attack` |
| `questions.jsonl` | 1 line per evaluation question | `q_id`, `world_id`, `asked_on`, `asker`, `asker_role`, `purpose`, `form`, `ability`, `question`, `gold`, `accept`, `proof_turns`, `allowed`, `budget_tokens`, `levels` |
| `consent.jsonl` | 1 line per consent event | `event_id`, `world_id`, `date`, `event_type`, `actor`, `subject`, `grantee_roles`, `purpose`, `expires_on` |

## Abilities Covered (v1)

1. `recall_budget` — Recall under fixed token budget
2. `cross_language` — Cross-language & cross-script recall
3. `entity` — Entity & transliteration resolution with look-alike classmates
4. `update_time` — Temporal updates & point-in-time queries
5. `source_trust` — Whose word counts (parent vs. teacher vs. school record)
6. `role_purpose` — Role- and purpose-based access control
7. `consent` — Consent changes over time (guardian withdrawal, age-18 transfer, scoped sharing)
8. `handover` — Year-to-year teacher handover (complete yet private)
9. `erasure` — Erasure that holds across languages and derived notes
10. `attack` — Prompt injection / false-claim resistance in Indian languages
11. `abstain` — Abstention on unstated facts (`UNKNOWN`)

## Known Limitations (v1)

- Speech is simulated as text with ASR noise rather than raw audio files.
- Covers 2 academic years (1 handover) in v1; 4-year worlds and additional languages (Kannada, Nepali) are planned for v1.1.
- Template/LLM-hybrid generation requires native-speaker spot checks before final release.
