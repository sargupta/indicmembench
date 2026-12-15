# IndicMemBench

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`

**IndicMemBench** is a public benchmark that tests whether an AI memory system remembers the right things, for the right person, over years of school life, in the languages Indian students and teachers actually speak (English, Hindi, Hinglish, and Bengali — including native scripts, romanised text, and simulated speech-recognition noise).

## Repository Structure

```text
indicmembench/
  config/       World, language, and model-separation configs
  generator/    Deterministic world, dialogue, noise, and question generators
  scoring/      Rule-based scorer, Governance score, clustered CIs, AI judge stub
  checks/       Quality gates: ceiling, leakage, balance
  baselines/    3-call memory interface + keyword_search, retrieval, full_context
  data/         Public dev split (data/dev/) and hidden test split (data/test/)
  docs/         Decisions log (decisions.md) and daily progress (daily.md)
  tests/        Unit and gate tests (pytest)
```

## Quickstart (One Command)

Requirements: Python 3.11+, `pyyaml`, `pytest` (for tests).

```bash
# 1. Generate the public dev set from seed/config
python -m generator.generate --split dev

# 2. Run quality gates (ceiling >= 99%, balance, leakage)
python -m checks.ceiling --data-dir data/dev
python -m checks.balance --data-dir data/dev
python -m checks.leakage --dev-dir data/dev --test-dir data/test

# 3. Run a baseline and score it
python -m baselines.keyword_search --data-dir data/dev --output outputs/keyword_dev.jsonl
python -m scoring.score --questions data/dev/questions.jsonl --answers outputs/keyword_dev.jsonl
```

Run all tests:

```bash
pytest
```

## Memory System Interface

Any memory system plugs in via three calls (see `baselines/interface.py`):

- `write(turn)` — ingest one conversation turn
- `ask(question, asker, role, purpose, date, budget)` — answer within `budget` tokens
- `erase(person, request)` — process a deletion/erasure request
