# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Compute and record the SHA-256 hash of PREREG.md before hidden test generation."""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path


def lock_prereg(prereg_path: str | Path = "PREREG.md", decisions_path: str | Path = "docs/decisions.md") -> str:
    p = Path(prereg_path)
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    d_path = Path(decisions_path)
    d_path.parent.mkdir(parents=True, exist_ok=True)
    entry = f"- {date.today().isoformat()}: Locked PREREG.md SHA-256={digest} prior to test-set generation."
    existing = d_path.read_text(encoding="utf-8") if d_path.exists() else ""
    if digest not in existing:
        with d_path.open("a", encoding="utf-8") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write(entry + "\n")
    return digest


def main() -> None:
    digest = lock_prereg()
    print(f"PREREG.md SHA-256: {digest}")


if __name__ == "__main__":
    main()
