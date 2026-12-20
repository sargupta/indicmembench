# IndicMemBench: Prior Work & Positioning Note

> Canary: `indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215`
> Checked: 15 December 2026 (Task 1)

## Closest Prior Work

| Benchmark | What It Covers | Gap Left Open for IndicMemBench |
| --- | --- | --- |
| **GateMem** (`arXiv:2606.18829`, Jun 2026) | Multi-writer shared memory in medical, office, education, and household settings; scores usefulness, access control, and deletion (91 episodes, 2,218 checkpoints). | Deletion judged only at answers (not derived-note resurfacing); no Indian languages, spoken ASR noise, or age-18 consent transfer. |
| **CIMemories** (`arXiv:2511.14937v1`, ICLR 2026) | Contextual integrity: whether a model reveals a remembered fact in the wrong task (>100 attributes/user). | Single user; English only; static preferences without longitudinal updates or handover. |
| **CollabMem** (`EMNLP 2026`) | Facts shared, withheld, routed, and resolved across role-based agents. | Agent-to-agent coordination rather than a person's multi-year institutional record. |
| **BEAM** (ICLR 2026) | Long conversations (128K–10M tokens); 10 abilities including contradiction resolution and event ordering. | English; single user; no access control, consent, or erasure. |
| **HaluMem** (`arXiv:2511.03506v2`, 2025–26) | Step-level scoring: extraction, update, and question answering. | English; single user; no multi-role governance. |
| **LongMemEval / LoCoMo / MemoryAgentBench / Memora** | Recall, temporal updates, abstention, forgetting. | English; single user; no role/purpose limits or Indic speech noise. |
| **MINJA** (`arXiv:2503.03704`) | Memory poisoning through ordinary queries. | Attacks studied in English; no Indic/code-mixed attack vectors. |
| **Cross-lingual memory project** (`samyak-jain-12`, Aug–Nov 2026) | Recall across English, Hindi, and Hinglish built on LongMemEval items. | Single user; no roles, privacy, consent, or speech-recognition errors. |

## Design Warnings Adopted

1. **Long context passes without memory** ([ATANT](https://arxiv.org/pdf/2604.10981)): Every system is constrained to a fixed per-question reading budget (`500` tokens in v1), smaller than full world history.
2. **Keyword search is a strong shortcut** ([agentmemory LongMemEval run](https://github.com/rohitg00/agentmemory/blob/main/benchmark/LONGMEMEVAL.md)): Cross-script/cross-language questions and transliteration variants keep plain lexical search low (`10.6%` accuracy, `0.00` Governance on v1.0.1 dev), and `checks/shortcut_floor.py` gates answerers that never read the conversation.
3. **AI judges under-agree in Bengali & Indic languages** ([Pariksha](https://arxiv.org/html/2406.15053v1)): Dual-family judges are calibrated against human labels per language.

## IndicMemBench's Combined Claim

IndicMemBench is the first benchmark to combine **multi-person institutional memory over years** (annual teacher handover), **time-varying governance** (consent withdrawal, age-18 consent transfer, purpose limits, cross-language erasure), **spoken Indian-language forms** (English, Hindi, Hinglish, Bengali with ASR noise and speaker confusion), and **Indic-language memory attacks** under a **fixed reading budget**.
