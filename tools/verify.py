"""Reproduce the exported task and score reports without changing tracked files."""

import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)


def main():
    run("tools/test_evaluate.py")
    with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
        target = Path(scratch)
        run("tools/evaluate.py", "--output", target / "baselines.json",
            "--export-prompts", target / "prompts.json")
        run("tools/evaluate.py", "--candidate", "results/trial-answer.json",
            "--output", target / "trial-report.json")

        for path in ("data/prompts.json", "results/baselines.json", "results/trial-report.json"):
            saved = ROOT / path
            generated = target / saved.name
            # Normalize platform line endings and compare every other character.
            if generated.read_text(encoding="utf-8") != saved.read_text(encoding="utf-8"):
                raise SystemExit(f"Reproduction failed for {path}")
            print(f"Verified {path}")


if __name__ == "__main__":
    main()
