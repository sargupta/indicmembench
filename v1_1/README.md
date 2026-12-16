# IndicMemBench v1.1 & NeurIPS 2027 Extensions

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`

This directory holds the **v1.1 / NeurIPS 2027** upgrades separated from the frozen v1 release:

1. **4-year horizon & 3 annual handovers** (`multi_turn_world.py`, `config_v1_1.yaml`)
2. **Kannada (`kn_knda`, `kn_latn`) & Nepali (`ne_deva`, `ne_latn`)**
3. **Multi-turn fact synthesis** (facts split across 2–3 turns with self-corrections)
4. **Multi-guardian consent conflicts** (Guardian A grants, Guardian B withdraws) & **indirect erasure probes**
5. **TTS → ASR pipeline hook** (`tts_asr_hook.py`) with AI4Bharat **Vistaar** language profiles (`hi`, `bn`, `kn`, `ne`, `en`) for IndicWhisper / IndicConformer integration
6. **Ability #12 (`step_level` + HaluMem error localization)** (`step_level_scorer.py`): scores extraction, temporal update, retrieval, and final answer separately and localizes failure stage (`extraction_omission`, `extraction_fabrication`, `update_conflict`, `retrieval_miss`, `qa_reasoning`)
7. **BEAM schema adapter** (`beam_adapter.py`): exports IndicMemBench questions/answers/scores into `mohammadtavakoli78/BEAM` JSONL format (`answers.jsonl` & `scores.jsonl`)

Run v1.1 tests:

```bash
pytest v1_1/test_v1_1.py -v
```
