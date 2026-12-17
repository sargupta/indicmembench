# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Benchmark all memory storage architectures side-by-side via the 4-layer profiler."""

from __future__ import annotations

import argparse
import json

from baselines.fact_memory import StructuredMemoryBaseline
from baselines.full_context import FullContextBaseline
from baselines.keyword_search import KeywordSearchBaseline
from v1_1.bridges.gatemem_audit import compute_strict_mgs
from v1_1.harness.layer_profiler import profile_memory_system
from v1_1.storage.paged_memory import PagedMemoryBackend
from v1_1.storage.summary_tree import SummaryTreeBackend
from v1_1.storage.temporal_kg import TemporalKGBackend
from v1_1.storage.vector_rag import VectorRAGBackend


def compare_all_architectures(
    data_dir: str = "data/dev",
    model_family: str | None = None,
    model_id: str | None = None,
) -> list[dict]:
    """Run all 7 storage/baseline architectures and return 4-layer + strict MGS results."""
    factories = [
        KeywordSearchBaseline,
        lambda: FullContextBaseline(model_family=model_family, model_id=model_id),
        lambda: VectorRAGBackend(model_family=model_family, model_id=model_id),
        lambda: StructuredMemoryBaseline(model_family=model_family, model_id=model_id),
        lambda: TemporalKGBackend(model_family=model_family, model_id=model_id),
        lambda: PagedMemoryBackend(model_family=model_family, model_id=model_id),
        lambda: SummaryTreeBackend(model_family=model_family, model_id=model_id),
    ]
    results = []
    for fac in factories:
        prof = profile_memory_system(fac, data_dir)
        prof["gatemem_strict"] = compute_strict_mgs(prof)
        results.append(prof)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare all memory storage architectures.")
    parser.add_argument("--data-dir", default="data/dev")
    parser.add_argument("--model-family", default=None)
    parser.add_argument("--model-id", default=None)
    args = parser.parse_args()
    rows = compare_all_architectures(args.data_dir, model_family=args.model_family, model_id=args.model_id)
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
