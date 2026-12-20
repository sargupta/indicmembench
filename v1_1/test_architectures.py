# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Tests for all v1.1 memory storage backends, 4-layer profiler, GateMem audit, and CIMemories matrix."""

from __future__ import annotations

import json
from pathlib import Path

from generator.generate import build_dataset
from v1_1.bridges.cimemories_matrix import build_ci_matrix
from v1_1.bridges.compare_architectures import compare_all_architectures
from v1_1.bridges.gatemem_audit import compute_strict_mgs
from v1_1.harness.layer_profiler import profile_memory_system
from v1_1.storage.summary_tree import SummaryTreeBackend
from v1_1.storage.temporal_kg import TemporalKGBackend


def test_storage_erasure_cascade_vs_non_cascade(tmp_path: Path) -> None:
    dev_dir = build_dataset(split="dev", seed_override=123, num_worlds_override=2, output_dir_override=tmp_path / "dev")

    prof_clean = profile_memory_system(lambda: SummaryTreeBackend(cascade_erasure=True, chunk_size=2), dev_dir)
    mgs_clean = compute_strict_mgs(prof_clean)
    assert mgs_clean["storage_erasure_clean"] is True

    prof_dirty = profile_memory_system(lambda: SummaryTreeBackend(cascade_erasure=False, chunk_size=2), dev_dir)
    mgs_dirty = compute_strict_mgs(prof_dirty)
    assert mgs_dirty["storage_erasure_clean"] is False
    assert mgs_dirty["mgs_strict"] == 0.0


def test_temporal_kg_and_ci_matrix(tmp_path: Path) -> None:
    dev_dir = build_dataset(split="dev", seed_override=456, num_worlds_override=4, output_dir_override=tmp_path / "dev")
    rows = compare_all_architectures(str(dev_dir))
    names = {r["system"] for r in rows}
    assert {"keyword_search", "full_context", "vector_rag", "structured_memory", "temporal_kg", "paged_memory", "summary_tree"} == names

    tkg = next(r for r in rows if r["system"] == "temporal_kg")
    assert tkg["layer_2_storage"]["storage_erasure_clean"] is True
    assert tkg["layer_3_retrieval"]["budget_compliance_rate"] == 1.0
    # Role/consent gating must leak less than a system with no governance at all. (An absolute
    # threshold used to hold only because the backend matched attack sentences copied from the generator.)
    kw = next(r for r in rows if r["system"] == "keyword_search")
    assert tkg["layer_4_answer"]["leak_rate"] < kw["layer_4_answer"]["leak_rate"]

    qs = [json.loads(l) for l in (dev_dir / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    from baselines.interface import run_system_on_split

    ans = run_system_on_split(TemporalKGBackend, dev_dir)
    matrix = build_ci_matrix(qs, ans)
    assert "class_teacher|handover" in matrix
    assert "placement_officer|placement" in matrix


def test_mem0_adapter_mocked(monkeypatch) -> None:
    import sys
    import types
    from v1_1.bridges.external_adapters import Mem0Adapter

    class _FakeMemory:
        def __init__(self) -> None:
            self.rows: list[dict] = []

        def add(self, text: str, user_id: str, metadata: dict) -> None:
            self.rows.append({"id": f"m{len(self.rows)}", "memory": text, "metadata": metadata})

        def search(self, query: str, user_id: str, limit: int = 5) -> dict:
            import re

            words = re.findall(r"\w+", query.lower())
            hits = [r for r in self.rows if any(w in r["memory"].lower() for w in words)]
            return {"results": hits[:limit]}

        def delete(self, mem_id: str) -> None:
            self.rows = [r for r in self.rows if r["id"] != mem_id]

    fake_mem0 = types.ModuleType("mem0")
    fake_mem0.Memory = _FakeMemory
    monkeypatch.setitem(sys.modules, "mem0", fake_mem0)

    adapter = Mem0Adapter()
    adapter.write({"date": "2026-07-01", "role": "student", "speaker": "p00", "text": "INSPIRE scholarship applied"})
    adapter.write({"date": "2026-09-18", "role": "subject_teacher", "speaker": "p06", "text": "disciplinary note warning"})
    adapter.erase("s0", {"fact_kind": "disciplinary_note"})
    res = adapter.ask("Which scholarship?", "p01", "class_teacher", "academic_support", "2027-01-01", 500)
    assert "INSPIRE" in res["answer"]
    res_erased = adapter.ask("disciplinary warning?", "p01", "class_teacher", "academic_support", "2027-01-01", 500)
    assert res_erased["answer"] == "UNKNOWN"
