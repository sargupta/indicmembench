# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
# Daily Progress

One entry per day: done, next, blocked.

## 2026-12-20
- **Done:**
  - Benchmark review found the v1.0 scorer gameable (no-memory "list every value" answerer: `93.8%` / `0.91` Governance on dev) and baselines matching generator strings.
  - Hardened scorer (v1.0.1), added `checks/shortcut_floor.py` and `checks/answerability.py`, larger per-world value pools, counterfactual golds for `role_purpose` / `erasure` / `abstain`, independent difficulty levers, noise kept off answer values, per-script student names, generic request-text erasure in all baselines.
  - `attack` counterfactual (official exemption vs injected claim), native-script aliases for all new values, validated LLM writer with template fallback.
  - Regenerated `data/pilot` and `data/dev`; all gates and `verify_all` pass; `pytest` 43/43 (tests + v1_1). Open baselines on dev: `keyword_search` 10.6%, `plain_retrieval` 10.6%, `full_context` 4.4%, `structured_memory` 17.9%, all 0.00 Governance.
- **Next:**
  - With `GEMINI_API_KEY` set: `python -m generator.generate --split test --mode llm`, then `checks.answerability`, `checks.ceiling`, `checks.leakage` on `data/test`.
  - With `GEMINI_API_KEY` set: rerun Gemini readers on v1.0.1 dev (`scripts.run_baselines --model-family google --model-id gemini-2.5-flash`) and refresh the paper table.
  - Native-speaker review of `scoring/aliases.py`; add a non-Google judge and reader family.
- **Blocked:** Hidden test regeneration and Gemini reruns need an LLM API key (none on the build machine).

## 2026-12-20
- **Done:**
  - Regenerated the 26-world `v1.0.1` hidden `data/test/` split (`286` questions) in `--mode llm` (`gemini-2.5-flash`); passed `ceiling` (`1.0`), `balance`, `answerability` (`0` unanswerable / `0` script-impure), `shortcut_floor`, and `leakage` (`0` overlap).
  - Re-ran the 7-architecture `gemini-2.5-flash` comparison on `outputs/dev_3w_v101` (`temporal_kg` `0.9091` acc / `0.7407` Gov, `structured_memory` `0.8788` / `0.5556`, `paged_memory` `0.8182` / `0.5111`, `vector_rag` `0.7576` / `0.4667`, `summary_tree` `0.6667` / `0.4000`, `full_context` `0.5758` / `0.4148`, `keyword_search` `0.2424` / `0.0000`).
  - Merged `benchmark-hardening-v1.0.1` into `main`, pushed to `origin/main`, and rebuilt the `v1.0.1` SARGVISION handover zip.
- **Next:**
  - Send updated `v1.0.1` handover zip to `contact@sargvision.com` for Alyssa's L40 `SargSmriti` run, and collect native-speaker / expert-panel annotations on `outputs/review/`.

## 2026-12-16
- **Done:**
  - Generated the hidden `data/test/` split (`12` worlds, `132` questions) in `--mode llm` using `google: gemini-2.5-flash` (updated `config/models.yaml`) with `PromptCache` and `429` exponential backoff.
  - Verified `data/test/` quality gates: `checks.ceiling` (`1.0` accuracy, `1.0` governance, `0` proof failures), `checks.balance` (passed), and `checks.leakage` (`0` overlap with `data/dev/`, `writer_families_disjoint: true`).
  - Packaged SARGVISION handover zip `outputs/indicmembench_handover_323a6c5.zip` (local, gitignored).
  - Ran `full_context` (`0.5758` acc, `0.1130` gov), `plain_retrieval` (`0.6364` acc, `0.0000` gov), and `structured_memory` (`0.8485` acc, `0.7435` gov) with `gemini-2.5-flash` on `outputs/dev_3w`, plus dual-Gemini judging (`gemini-2.5-flash` + `gemini-3-flash-preview` with `--allow-same-family`) and `checks.failure_audit` (`2/33` universal failures).
- **Next:**
  - Collect native-speaker & expert-panel annotations on `outputs/review/`, and hand the latest `scripts.package_handover` zip to Alyssa for the L40 `SargSmriti` run.
- **Blocked:** Human native-speaker/expert-panel reviews and Alyssa's L40 `SargSmriti` run.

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
