"""Derive the observable interface of a task package from the pinned source.

The curator owns this record. `tlacurator sync` regenerates every package,
so use this script only to inspect or to rebuild one package. The derivation
itself lives in `tla_dataset_curator.interfaces`.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from tla_toolkit.semantics import SemanticsUnavailable
from tla_agent_bench.task_package import TASK_INTERFACE
from tla_dataset_curator.interfaces import derive_interface


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("package", type=Path, nargs="+")
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare with the committed record instead of writing it",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite a committed record",
    )


def run(args: argparse.Namespace) -> int:

    agreed = differed = written = skipped = failed = 0
    for package in args.package:
        target = package.resolve() / TASK_INTERFACE
        try:
            record, notes = derive_interface(package)
        except (SemanticsUnavailable, ValueError, OSError) as error:
            print(f"{package.name}: error: {error}", flush=True)
            failed += 1
            continue

        if args.check:
            if not target.is_file():
                print(f"{package.name}: absent", flush=True)
                skipped += 1
                continue
            committed = yaml.safe_load(target.read_text(encoding="utf-8"))
            if committed == record:
                agreed += 1
                print(f"{package.name}: agrees", flush=True)
                continue
            differed += 1
            old = committed.get("interface", {})
            new = record["interface"]
            for field in ("constants", "variables", "actions", "operators"):
                before, after = set(old.get(field, [])), set(new.get(field, []))
                if before != after:
                    print(
                        f"{package.name}: {field}"
                        f" only-committed={sorted(before - after)}"
                        f" only-derived={sorted(after - before)}",
                        flush=True,
                    )
            continue

        if target.is_file() and not args.force:
            print(f"{package.name}: keeps the committed record", flush=True)
            skipped += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(yaml.safe_dump(record, sort_keys=False), encoding="utf-8")
        written += 1
        for note in notes:
            print(f"{package.name}: review: {note}", flush=True)
        print(
            f"{package.name}: wrote {len(record['interface']['actions'])} actions",
            flush=True,
        )

    if args.check:
        print(f"\nagrees {agreed} | differs {differed} | absent {skipped} | error {failed}")
        return 0 if differed == 0 and failed == 0 else 1
    print(f"\nwrote {written} | kept {skipped} | error {failed}")
    return 0 if failed == 0 else 1
