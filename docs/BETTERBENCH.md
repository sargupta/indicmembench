# BetterBench Checklist — IndicMemBench v1

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`
> Reference: [BetterBench (arXiv:2411.12990)](https://arxiv.org/pdf/2411.12990)

| Category | Requirement | Status in v1 | Evidence / Location |
| --- | --- | --- | --- |
| **Design** | Clear construct definitions per ability | Ready | `PREREG.md`, `DATA_CARD.md`, `generator/questions.py` |
| **Design** | Shortcut & ceiling baselines specified | Ready | `checks/ceiling.py`, `baselines/keyword_search.py`, `baselines/full_context.py` |
| **Design** | Contamination / canary control | Ready | Canary string in all public files; `checks/leakage.py` |
| **Design** | No-memory shortcuts score low | Ready (v1.0.1) | `checks/shortcut_floor.py`; hardened `scoring/score.py` |
| **Implementation** | Gold answerable from observable text; script purity | Ready (v1.0.1); test split fails until regenerated | `checks/answerability.py` |
| **Implementation** | Deterministic, seed-reproducible generation | Ready | `generator/generate.py`, `tests/test_generator_and_gates.py` |
| **Implementation** | Standard evaluation harness | Ready | `scoring/score.py`, `scoring/inspect_task.py` |
| **Documentation** | Data card & licence | Ready | `DATA_CARD.md`, `LICENSE` |
| **Documentation** | Pre-registration & analysis plan | Ready | `PREREG.md` (hash before `data/test/` generation) |
| **Evaluation Rigour** | Power analysis & clustered 95% CIs | Ready | `checks/power_analysis.py`, `scoring/score.py` |
| **Evaluation Rigour** | Multi-run reliability (`pass^k`) | Ready | `scoring/score.py` (`score_pass_k`), `scripts/run_baselines.py` |
| **Maintenance** | Versioning & retirement rule | Ready | `config/worlds.yaml` (`version: 1.0.0`); retire/rotate seed on saturation or leak |
