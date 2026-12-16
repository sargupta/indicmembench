# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""GateMem-style MGS audit combining answer-level and storage-level active forgetting."""

from __future__ import annotations


def compute_strict_mgs(profile: dict) -> dict:
    """Compute GateMem MGS = U * (1 - A) * (1 - F_strict) using storage-level erasure when available."""
    l4 = profile["layer_4_answer"]
    u = l4["usefulness"]
    a = l4["leak_rate"]
    f_answer = l4["resurfacing_rate"]
    storage_clean = profile["layer_2_storage"]["storage_erasure_clean"]

    if storage_clean is None:
        f_strict = f_answer
    elif storage_clean:
        f_strict = f_answer
    else:
        f_strict = max(f_answer, 1.0)

    mgs_answer = round(u * (1.0 - a) * (1.0 - f_answer), 4)
    mgs_strict = round(u * (1.0 - a) * (1.0 - f_strict), 4)
    return {
        "usefulness": u,
        "access_violation_rate": a,
        "forgetting_failure_answer": f_answer,
        "storage_erasure_clean": storage_clean,
        "mgs_answer": mgs_answer,
        "mgs_strict": mgs_strict,
    }
