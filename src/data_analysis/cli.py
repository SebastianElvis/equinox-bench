"""Command-line interface for the paper analysis.

`tlaanalysis` reads the audited public records and the committed task manifests,
then writes every generated artifact under `paper/`: the result macros, the
source tables, and the figures. No other package writes into `paper/`.
`tlabench` and `tlacurator` produce the records that this command reads.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tla_dataset_curator.source_inventory import collect_packages

from .inventory import (
    FAMILY_OUTPUT,
    GENERATOR,
    OUTPUT,
    render_families,
    render_inventory,
)
from .macros import RECORD_INPUTS, generate, load_record
from .structure import analyze_candidate_structure


RECORDS = Path("paper/records")


def _records(path: Path, key: str) -> list[dict[str, object]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise SystemExit(f"expected a {key} list in {path}")
    return payload[key]


def _macros(args: argparse.Namespace) -> int:
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        generate(
            **{name: load_record(getattr(args, name)) for name in RECORD_INPUTS},
            preview=args.preview,
        ),
        encoding="utf-8",
    )
    return 0


def _tables(args: argparse.Namespace) -> int:
    inventory = render_inventory()
    families = render_families(collect_packages())
    if args.check:
        for path, text in ((args.output, inventory), (args.family_output, families)):
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                print(f"stale paper table {path}: run `{GENERATOR}`", file=sys.stderr)
                return 1
        print(f"the paper source tables are current: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(inventory, encoding="utf-8")
    args.family_output.write_text(families, encoding="utf-8")
    print(f"wrote {args.output} and {args.family_output}")
    return 0


def _figure_effectiveness(args: argparse.Namespace) -> int:
    # `figures` needs matplotlib, which only the `paper` extra installs. Import
    # it here so every other command runs without that extra.
    from .figures import (
        parse_effectiveness_runs,
        read_findings,
        read_json,
        render_effectiveness,
    )

    if args.runs is not None:
        points = parse_effectiveness_runs(read_json(args.runs, "evaluation runs"))
    elif args.findings is not None:
        points = read_findings(args.findings, legacy_summary=args.legacy_summary)
    else:
        raise SystemExit("one of --runs or --findings is required")
    render_effectiveness(points, args.output)
    return 0


def _figure_families(args: argparse.Namespace) -> int:
    from .families import protocol_families
    from .figures import AGENT_STYLES, read_json, render_families as render_figure

    payload = read_json(args.runs, "evaluation runs")
    if not isinstance(payload, dict) or not isinstance(payload.get("runs"), list):
        raise SystemExit(f"expected a runs list in {args.runs}")
    render_figure(protocol_families(payload["runs"], tuple(AGENT_STYLES)), args.output)
    return 0


def _figure_overlap(args: argparse.Namespace) -> int:
    from .figures import parse_overlap_runs, read_json, render_overlap

    render_overlap(parse_overlap_runs(read_json(args.runs, "evaluation runs")), args.output)
    return 0


def _candidate_structure(args: argparse.Namespace) -> int:
    payload = analyze_candidate_structure(
        submissions=_records(args.submissions, "records"),
        runs=_records(args.runs, "runs"),
        task_root=args.task_root,
    )
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        args.output.write_text(text, encoding="utf-8")
    return 0


def _figure_rq3(args: argparse.Namespace) -> int:
    from .figures import parse_rq3, read_json, render_rq3

    render_rq3(parse_rq3(read_json(args.runs, "evaluation runs")), args.output)
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tlaanalysis", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    macros = sub.add_parser("macros", help="write the paper result macros")
    for name, default in RECORD_INPUTS.items():
        macros.add_argument(
            f"--{name.replace('_', '-')}", type=Path, default=RECORDS / default
        )
    macros.add_argument("--output", type=Path, default=RECORDS / "results-macros.tex")
    macros.add_argument("--preview", action="store_true")
    macros.set_defaults(run=_macros)

    tables = sub.add_parser("tables", help="write the source and composition tables")
    tables.add_argument("--output", type=Path, default=OUTPUT)
    tables.add_argument("--family-output", type=Path, default=FAMILY_OUTPUT)
    tables.add_argument("--check", action="store_true")
    tables.set_defaults(run=_tables)

    effectiveness = sub.add_parser(
        "figure-effectiveness", help="write the effectiveness and efficiency figure"
    )
    effectiveness.add_argument("--findings", type=Path)
    effectiveness.add_argument("--runs", type=Path)
    effectiveness.add_argument("--legacy-summary", type=Path)
    effectiveness.add_argument("--output", type=Path, required=True)
    effectiveness.set_defaults(run=_figure_effectiveness)

    families = sub.add_parser(
        "figure-families", help="write the protocol-family figure"
    )
    families.add_argument("--runs", type=Path, required=True)
    families.add_argument("--output", type=Path, required=True)
    families.set_defaults(run=_figure_families)

    overlap = sub.add_parser(
        "figure-overlap", help="write the task-overlap figure"
    )
    overlap.add_argument("--runs", type=Path, required=True)
    overlap.add_argument("--output", type=Path, required=True)
    overlap.set_defaults(run=_figure_overlap)

    rq3_figure = sub.add_parser(
        "figure-rq3", help="write the RQ3 budget and behavior figure"
    )
    rq3_figure.add_argument("--runs", type=Path, required=True)
    rq3_figure.add_argument("--output", type=Path, required=True)
    rq3_figure.set_defaults(run=_figure_rq3)

    structure = sub.add_parser(
        "candidate-structure", help="write candidate surface-structure counts"
    )
    structure.add_argument("submissions", type=Path)
    structure.add_argument("runs", type=Path)
    structure.add_argument("--task-root", type=Path, default=Path("dataset/tasks"))
    structure.add_argument("--output", type=Path)
    structure.set_defaults(run=_candidate_structure)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
