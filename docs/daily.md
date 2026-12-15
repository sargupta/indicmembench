# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
# Daily Progress

One entry per day: done, next, blocked.

## 2026-12-15
- **Done:**
  - Scaffolded full `indicmembench` repo, configs, `PREREG.md` (locked SHA-256 `5575e04ef66154cc5a3fd904b906f6511adf9198ff20e77d38139330da6228da`), `DATA_CARD.md`, `docs/prior_work.md`, `docs/BETTERBENCH.md`, and `docs/paper_draft.md`.
  - Built deterministic world/dialogue/noise/question generator (`--mode template` + `--mode llm` with SHA-256 `PromptCache`), all quality gates (`ceiling`, `balance`, `leakage`, `power_analysis`, `native_review`, `failure_audit`), scoring suite (`Governance`, clustered 95% CIs, `pass^k`, paired comparisons, dual-LLM judge, Inspect wrapper), 3-call baseline interface + baselines, and handover packager.
  - Verified `pytest -v` (10/10 passing), 10-world pilot (`339.55` tokens/student-year, `recommended_num_worlds: 26`), and 20-world dev baselines (`keyword_search` 6.82%, `plain_retrieval` 6.36%, `full_context` 11.36%, all 0.0 governance score).
  - Exported native-speaker CSVs (6 language forms) and `expert_rubric_sample.csv` to `outputs/review/`.
- **Next:**
  - Set `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` / `OPENAI_API_KEY` to run `--mode llm` generation, 3-family LLM reader baselines, and dual-LLM judge calibration.
  - Collect native-speaker and expert-panel annotations on `outputs/review/`.
  - Generate hidden `data/test/` (`--mode llm`), verify `checks.leakage`, and run `scripts.package_handover` for Alyssa's L40 `SargSmriti` run.
- **Blocked:** Live LLM generation, dual-LLM judging, and 3-family LLM reader baselines await API keys; human checks await native speakers / expert panel; `SargSmriti` scores await L40 handover.
