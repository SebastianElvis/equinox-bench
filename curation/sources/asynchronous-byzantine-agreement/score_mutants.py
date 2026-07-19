#!/usr/bin/env python3
"""Score dev-09 retained mutants in parallel with the local evaluator."""
from __future__ import annotations

import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TASK = ROOT / "tasks/dev/asynchronous-byzantine-agreement"
MUTANTS = ROOT / "curation/mutants/asynchronous-byzantine-agreement"
RESULTS = (
    ROOT / "curation/sources/asynchronous-byzantine-agreement/mutant-results"
)


def score(directory: Path) -> tuple[str, int]:
    output = RESULTS / f"{directory.name}.json"
    command = [
        str(ROOT / ".venv/bin/tlabench"), "score", str(TASK), str(directory),
        "--jar", str(ROOT / "tools/tla2tools.jar"), "--workers", "2",
        "--curation", "--output", str(output),
    ]
    process = subprocess.run(
        command, cwd=ROOT, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, check=False,
    )
    return directory.name, process.returncode


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    directories = sorted(path for path in MUTANTS.iterdir() if path.is_dir())
    with ThreadPoolExecutor(max_workers=4) as executor:
        outcomes = list(executor.map(score, directories))
    for identifier, returncode in outcomes:
        print(f"{identifier}: {returncode}")
    if any(returncode not in {0, 2} for _, returncode in outcomes):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
