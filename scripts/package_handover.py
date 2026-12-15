# Canary: indicmembench:canary:9f3a8c2e-7b41-4d09-a61e-20261215
"""Package data/dev, data/test, and scoring/ into a clean handover zip for SARGVISION."""

from __future__ import annotations

import argparse
import subprocess
import zipfile
from pathlib import Path


def _git_commit_short(root: Path) -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True).strip()
        return out or "uncommitted"
    except Exception:
        return "unknown"


def create_handover_zip(root_dir: str | Path = ".", output_dir: str | Path = "outputs") -> Path:
    root = Path(root_dir)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    commit = _git_commit_short(root)
    zip_path = out_dir / f"indicmembench_handover_{commit}.zip"

    include_dirs = [root / "data" / "dev", root / "data" / "test", root / "scoring"]
    include_files = [root / "config" / "worlds.yaml", root / "PREREG.md", root / "DATA_CARD.md"]

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for d in include_dirs:
            if not d.exists():
                continue
            for f in sorted(d.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts:
                    zf.write(f, f.relative_to(root))
        for f in include_files:
            if f.exists():
                zf.write(f, f.relative_to(root))
        zf.writestr("HANDOVER_COMMIT.txt", f"{commit}\n")

    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Create SARGVISION handover zip.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--output-dir", default="outputs")
    args = parser.parse_args()

    zp = create_handover_zip(args.root, args.output_dir)
    print(f"Created handover package: {zp}")


if __name__ == "__main__":
    main()
