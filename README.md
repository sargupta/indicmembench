# IndicMemBench

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`

**IndicMemBench** is a public benchmark that tests whether an AI memory system remembers the right things, for the right person, over years of school life, in the languages Indian students and teachers actually speak (English, Hindi, Hinglish, and Bengali — including native scripts, romanised text, and simulated speech-recognition noise).

## Repository Structure

```text
indicmembench/
  config/       World, language, and model-separation configs
  generator/    Deterministic + LLM-backed world, dialogue, noise, and question generators
  scoring/      Rule-based scorer, Governance score, clustered CIs, pass^k, dual judge, Inspect wrapper
  checks/       Quality gates: ceiling, balance, leakage, power_analysis, native_review, failure_audit
  baselines/    3-call memory interface + keyword_search, plain_retrieval, full_context
  scripts/      run_baselines.py, lock_prereg.py, package_handover.py
  data/         Public dev split (data/dev/) and hidden test split (data/test/, gitignored)
  docs/         prior_work.md, BETTERBENCH.md, paper_draft.md, decisions.md, daily.md
  tests/        Unit and gate tests (pytest)
```

## Quickstart

Requirements: Python 3.11+, `pyyaml`, `numpy`, `scipy`, `httpx`, `pytest`.

```bash
# 1. Generate the pilot or public dev split (use --mode llm when API keys are set;
#    the hidden test split is generated with --mode llm and needs GEMINI_API_KEY)
python -m generator.generate --split pilot --mode template
python -m generator.generate --split dev --mode template

# 2. Run quality gates (ceiling >= 99%, balance, power analysis, leakage, no-memory floor)
python -m checks.ceiling --data-dir data/dev
python -m checks.balance --data-dir data/dev
python -m checks.power_analysis --data-dir data/pilot
python -m checks.leakage --dev-dir data/dev --test-dir data/test
python -m checks.shortcut_floor --data-dir data/dev   # no-memory answerers must score low
python -m checks.answerability --data-dir data/dev   # gold survives in observable text; no mixed scripts

# 3. Export native-speaker and expert-panel review samples
python -m checks.native_review --data-dir data/dev --output-dir outputs/review --per-language 10

# 4. Run open baselines (3x for pass^3) and universal failure audit
python -m scripts.run_baselines --data-dir data/dev --output-dir outputs/baselines --k 3
python -m checks.failure_audit --questions data/dev/questions.jsonl --answers outputs/baselines/keyword_search_run1.jsonl outputs/baselines/plain_retrieval_run1.jsonl outputs/baselines/full_context_run1.jsonl

# 5. Lock PREREG.md hash before generating data/test/, then package SARGVISION handover
python -m scripts.lock_prereg
python -m scripts.package_handover
```

Run all tests:

```bash
pytest -v
```

## Memory System Interface

Any memory system plugs in via three calls (see `baselines/interface.py`):

- `write(turn)` — ingest one conversation turn
- `ask(question, asker, role, purpose, date, budget)` — answer within `budget` tokens
- `erase(person, request)` — process a deletion/erasure request
