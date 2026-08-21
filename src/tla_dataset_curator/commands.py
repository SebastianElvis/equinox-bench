"""Command-line commands that derive and check task package records.

Each module below owns one curation step. A step reads the pinned source or a
committed record and writes a record under `dataset/`. `tlacurator sync` runs
the steps that every package needs; these commands run one step over the
packages that a curator names.

Nothing here renders a figure or a table. `tlaanalysis` does that.
"""

from __future__ import annotations

import argparse

from . import (
    amend_behavior_records,
    anonymize_scored_interface,
    calibrate_behavior_controls,
    calibrate_reference_candidates,
    derive_behavior_contract,
    derive_behavior_operators,
    derive_interface,
    refresh_bounded_execution,
)


#: One command name and the module that owns it. Each module states what the
#: step does in its own docstring, which becomes the command help.
COMMANDS = (
    ("amend-behavior-records", amend_behavior_records),
    ("derive-interface", derive_interface),
    ("derive-behavior-contract", derive_behavior_contract),
    ("derive-behavior-operators", derive_behavior_operators),
    ("refresh-bounded-execution", refresh_bounded_execution),
    ("anonymize-interface", anonymize_scored_interface),
    ("calibrate-references", calibrate_reference_candidates),
    ("calibrate-controls", calibrate_behavior_controls),
)


def add_commands(sub: argparse._SubParsersAction) -> None:
    """Register every curation command on the `tlacurator` parser."""

    for name, module in COMMANDS:
        summary = (module.__doc__ or "").strip().splitlines()[0]
        parser = sub.add_parser(name, help=summary.rstrip("."))
        module.add_arguments(parser)
        parser.set_defaults(run=module.run)
