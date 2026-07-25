from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from tla_agent_bench.tla.probe import DEFAULT_TIMEOUT_SECONDS
from tla_agent_bench.tla.toolchain import TlaToolchain, ToolchainUnavailable
from tla_agent_bench.evaluator.validation import ValidationFailure

from .admit import admit_source
from .build_metadata import main as build_metadata
from .curation import audit_evaluator_api, audit_trace_corpus, record_mutant_audit
from .rationales import main as sync_rationales
from .sources.catalog import load_source_catalog
from .sync_properties import main as sync_properties


def _sync_all(*, check: bool) -> int:
    """Regenerate every derived record in dependency order.

    The property states come first, because the rationale records and the
    dataset metadata both read them. Every step runs even after an earlier
    step reports stale records, so `--check` names each stale generator.
    """

    arguments = ["--check"] if check else []
    status = 0
    for run in (sync_properties, sync_rationales, build_metadata):
        status = run(list(arguments)) or status
    return status


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tlacurator")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("list-sources")

    # Stage 1: admit and validate one source.
    admit = commands.add_parser("admit-source")
    admit.add_argument("manifest", type=Path)
    admit.add_argument("--checkout", type=Path, required=True)
    admit.add_argument(
        "--external-checkout",
        action="append",
        default=[],
        metavar="SOURCE_ID=PATH",
    )
    admit.add_argument("--output", type=Path, required=True)
    admit.add_argument("--config", action="append")
    admit.add_argument("--jar", type=Path)
    admit.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    admit.add_argument("--workers", type=int, default=1)
    admit.add_argument("--max-heap-gb", type=int)

    # Stage 3: re-synchronize every generated record.
    sync = commands.add_parser("sync")
    sync.add_argument("--check", action="store_true")

    audit_traces = commands.add_parser("audit-traces")
    audit_traces.add_argument("task", type=Path)
    audit_traces.add_argument("golden", type=Path)
    audit_traces.add_argument("--jar", type=Path)
    audit_traces.add_argument("--jobs", type=int, default=1)
    audit_traces.add_argument("--output", type=Path, required=True)

    audit_mutants = commands.add_parser("record-mutant-audit")
    audit_mutants.add_argument("task", type=Path)
    audit_mutants.add_argument("results", type=Path)
    audit_mutants.add_argument("--output", type=Path, required=True)

    audit_api = commands.add_parser("audit-evaluator-api")
    audit_api.add_argument("task", type=Path)
    audit_api.add_argument("--jar", type=Path)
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
        if args.command == "list-sources":
            catalog = load_source_catalog()
            print(json.dumps(catalog.model_dump(mode="json"), indent=2))
            return 0
        if args.command == "sync":
            return _sync_all(check=args.check)
        if args.command == "admit-source":
            result = admit_source(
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
            return 0 if result["admitted"] else 2
        if args.command == "audit-traces":
            result = audit_trace_corpus(
                args.task,
                args.golden,
                TlaToolchain(args.jar),
                audit_output=args.output,
                jobs=args.jobs,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "record-mutant-audit":
            result = record_mutant_audit(
                args.task,
                args.results,
                audit_output=args.output,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "audit-evaluator-api":
            result = audit_evaluator_api(args.task, TlaToolchain(args.jar))
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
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
