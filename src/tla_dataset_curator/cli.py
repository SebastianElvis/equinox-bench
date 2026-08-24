from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from tla_agent_bench.tla.probe import DEFAULT_TIMEOUT_SECONDS
from tla_toolkit.toolchain import ToolchainUnavailable
from tla_agent_bench.evaluator.validation import ValidationFailure

from .source_validation import validate_source
from .build_metadata import main as build_metadata
from .build_probe import add_commands as add_build_probe_commands
from .commands import add_commands as add_curation_commands
from .rationales import main as sync_rationales
from .sources.catalog import load_source_catalog
from .sync_interfaces import main as sync_interfaces
from .sync_properties import main as sync_properties
from .validate_public_inputs import evaluation_task_ids, validate_selected


def _sync_all(*, check: bool) -> int:
    """Regenerate every derived record in dependency order.

    The public-input release gate runs before and after the generators. The
    first gate stops the sync if a scored task has an invalid public contract.
    The second gate uses the union of the old and new scored task sets. Thus,
    an interface change cannot hide a task by demoting it, and a newly promoted
    task cannot skip the gate. The observable interfaces come next, because a
    bounded-execution record
    reads them to decide which actions a run must reach. The property states
    come next, because the rationale records and the dataset metadata both
    read them. After the gate passes, every generator runs even if an earlier
    generator reports a stale record. Thus, `--check` names each stale record.

    This command writes records under `dataset/` only. `tlaanalysis tables`
    renders the paper tables that report the same source records.
    """

    # Stop before a generator can demote a selected task and make the next
    # release gate skip it. The gate must pass on the current selection.
    initial_task_ids = evaluation_task_ids()
    status = validate_selected(initial_task_ids)
    if status:
        return status
    arguments = ["--check"] if check else []
    for run in (
        sync_interfaces,
        sync_properties,
        sync_rationales,
        build_metadata,
    ):
        status = run(list(arguments)) or status
    final_task_ids = evaluation_task_ids()
    gate_status = validate_selected(initial_task_ids | final_task_ids)
    return status or gate_status


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tlacurator",
        description=(
            "Build and check the dataset. These commands import a source, "
            "derive the task records, and probe whether a task builds. They "
            "derive no benchmark score; `tlabench score` does that."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add_curation_commands(commands)
    add_build_probe_commands(commands)

    commands.add_parser(
        "list-sources", help="list the candidate source repositories"
    )

    def add_source_options(command: argparse.ArgumentParser) -> None:
        command.add_argument("manifest", type=Path)
        command.add_argument("--checkout", type=Path, required=True)
        command.add_argument(
            "--external-checkout",
            action="append",
            default=[],
            metavar="SOURCE_ID=PATH",
        )
        command.add_argument("--output", type=Path, required=True)
        command.add_argument("--config", action="append")
        command.add_argument("--jar", type=Path)
        command.add_argument(
            "--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
        )
        command.add_argument("--workers", type=int, default=1)
        command.add_argument("--max-heap-gb", type=int)

    # Stage 1: import and validate one source.
    add_source_options(
        commands.add_parser(
            "validate-source",
            help="import one source and check every source record",
        )
    )

    # Stage 3: re-synchronize every generated record.
    sync = commands.add_parser(
        "sync", help="regenerate every derived record under dataset/"
    )
    sync.add_argument(
        "--check",
        action="store_true",
        help="report each stale record instead of writing it",
    )

    return parser


def _external_checkouts(values: list[str]) -> dict[str, Path]:
    checkouts: dict[str, Path] = {}
    for declaration in values:
        source_id, separator, raw_path = declaration.partition("=")
        if not separator or not source_id or not raw_path:
            raise ValueError("--external-checkout must have form SOURCE_ID=PATH")
        if source_id in checkouts:
            raise ValueError(f"duplicate --external-checkout source ID: {source_id}")
        checkouts[source_id] = Path(raw_path)
    return checkouts


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        # A curation command carries its own handler. See commands.py.
        if hasattr(args, "run"):
            return args.run(args)
        if args.command == "list-sources":
            catalog = load_source_catalog()
            print(json.dumps(catalog.model_dump(mode="json"), indent=2))
            return 0
        if args.command == "sync":
            return _sync_all(check=args.check)
        if args.command == "validate-source":
            result = validate_source(
                args.manifest,
                checkout=args.checkout,
                output=args.output,
                external_checkouts=_external_checkouts(args.external_checkout),
                jar=args.jar,
                configs=args.config,
                timeout_seconds=args.timeout_seconds,
                workers=args.workers,
                max_heap_gb=args.max_heap_gb,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if result["source_validated"] else 2
    except (
        ValidationFailure,
        ValidationError,
        ToolchainUnavailable,
        ValueError,
        OSError,
    ) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
