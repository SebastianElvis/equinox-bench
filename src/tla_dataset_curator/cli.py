from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from tla_agent_bench.io import dump_json
from tla_agent_bench.intake import import_task_source
from tla_agent_bench.task_eval import (
    DEFAULT_TIMEOUT_SECONDS,
    pinned_toolchain,
    smoke_task,
)
from tla_agent_bench.toolchain import TlaToolchain, ToolchainUnavailable
from tla_agent_bench.validation import ValidationFailure

from .artifact_provenance import validate_artifact_provenance
from .build_metadata import main as build_metadata
from .curation import audit_evaluator_api, audit_trace_corpus, record_mutant_audit
from .rationales import main as sync_rationales
from .sources.catalog import load_source_catalog
from .sync_properties import main as sync_properties


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tlacurator")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("list-sources")

    sync = commands.add_parser("sync-properties")
    sync.add_argument("--check", action="store_true")

    rationales = commands.add_parser("sync-rationales")
    rationales.add_argument("--check", action="store_true")

    metadata = commands.add_parser("build-metadata")
    metadata.add_argument("--check", action="store_true")
    metadata.add_argument("--output", type=Path)

    validate_provenance = commands.add_parser("validate-provenance")
    validate_provenance.add_argument("manifest", type=Path)
    validate_provenance.add_argument("--root", type=Path)

    import_source = commands.add_parser("import-task-source")
    import_source.add_argument("manifest", type=Path)
    import_source.add_argument("--checkout", type=Path, required=True)
    import_source.add_argument(
        "--external-checkout",
        action="append",
        default=[],
        metavar="SOURCE_ID=PATH",
    )
    import_source.add_argument("--output", type=Path, required=True)

    smoke_source = commands.add_parser("smoke-task")
    smoke_source.add_argument("manifest", type=Path)
    smoke_source.add_argument("--root", type=Path)
    smoke_source.add_argument("--config", action="append")
    smoke_source.add_argument("--jar", type=Path)
    smoke_source.add_argument(
        "--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    smoke_source.add_argument("--workers", type=int, default=1)
    smoke_source.add_argument("--max-heap-gb", type=int)
    smoke_source.add_argument("--output", type=Path)

    audit_traces = commands.add_parser("audit-traces")
    audit_traces.add_argument("task", type=Path)
    audit_traces.add_argument("oracle", type=Path)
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
        if args.command == "sync-properties":
            return sync_properties(["--check"] if args.check else [])
        if args.command == "sync-rationales":
            return sync_rationales(["--check"] if args.check else [])
        if args.command == "build-metadata":
            arguments: list[str] = []
            if args.check:
                arguments.append("--check")
            if args.output is not None:
                arguments.extend(["--output", str(args.output)])
            return build_metadata(arguments)
        if args.command == "validate-provenance":
            _, result = validate_artifact_provenance(
                args.manifest,
                task_root=args.root,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "import-task-source":
            _, result = import_task_source(
                args.manifest,
                checkout=args.checkout,
                output=args.output,
                external_checkouts=_external_checkouts(args.external_checkout),
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "smoke-task":
            result = smoke_task(
                args.manifest,
                pinned_toolchain(args.jar, max_heap_gb=args.max_heap_gb),
                package_root=args.root,
                configs=args.config,
                timeout_seconds=args.timeout_seconds,
                workers=args.workers,
            )
            text = dump_json(result, args.output)
            if args.output is None:
                print(text, end="")
            return 0 if result["diagnostic_passed"] else 2
        if args.command == "audit-traces":
            result = audit_trace_corpus(
                args.task,
                args.oracle,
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
