# Decisions Log

One line per decision made during IndicMemBench development.

- 2026-12-15: Initialized repo with Python 3.11, `pyyaml`, and `pytest`; set `pythonpath = ["."]` in `pyproject.toml`.
- 2026-12-15: Added canary string `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215` across all public configs, docs, and generated JSONL metadata.
- 2026-12-15: Defaulted `LICENSE` to MIT for code; data licence (e.g., CC-BY-4.0) pending Abhishek's confirmation.
- 2026-12-15: Built deterministic template-based dialogue/question fallback in `generator/` so every quality gate (`rebuild`, `proof`, `ceiling`, `balance`, `leakage`) runs offline without token spend before scaling with LLM writers.
- 2026-12-15: Locked PREREG.md SHA-256=5575e04ef66154cc5a3fd904b906f6511adf9198ff20e77d38139330da6228da prior to test-set generation.
- 2026-12-15: Locked PREREG.md SHA-256=2ba7a5abeb0beb8c7ea9093dfeb07b9cd59c9c6c808f3888beb00b74540cd83b prior to test-set generation.
