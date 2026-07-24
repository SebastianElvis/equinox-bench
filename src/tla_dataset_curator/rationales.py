#!/usr/bin/env python3
"""Create and synchronize task curation dossiers."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence

from tla_agent_bench.dataset import PropertyName
from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.validation import (
    RATIONALE_EVIDENCE_END,
    RATIONALE_EVIDENCE_START,
    RATIONALE_GAPS_LABEL,
    RATIONALE_GAPS_END,
    RATIONALE_GAPS_START,
    RATIONALE_CRITERIA_LABELS,
    RATIONALE_REFERENCES_LABEL,
    RATIONALE_SECTIONS,
)

from .build_metadata import ROOT, derive_properties


SECTION_RE = re.compile(
    r"(?ms)^## (?P<name>[^\n]+)\n+(?P<body>.*?)(?=^## |\Z)"
)
EVIDENCE_BLOCK_RE = re.compile(
    re.escape(RATIONALE_EVIDENCE_START)
    + r".*?"
    + re.escape(RATIONALE_EVIDENCE_END),
    re.DOTALL,
)
GAPS_BLOCK_RE = re.compile(
    re.escape(RATIONALE_GAPS_START)
    + r".*?"
    + re.escape(RATIONALE_GAPS_END),
    re.DOTALL,
)

SUMMARY_HEADINGS = ("Summary", "What it is", "Source basis")
WHY_HEADINGS = (
    "Why selected",
    "Why it is chosen",
    "Why this task was chosen",
    "Benchmark value",
    "Lineage and classification",
)
CRITERIA_HEADINGS = ("Criteria", "Task criteria")
DISCRIMINATOR_HEADINGS = ("Key semantic discriminators",)
SCOPE_HEADINGS = (
    "Scope and assumptions",
    "Finite scopes",
    "Limits",
    "Admission limits",
)
PROVENANCE_HEADINGS = (
    "Provenance",
    "Provenance and status",
    "Artifact and prompt status",
    "Artifact and prompt derivation",
    "Imported files",
    "Status",
    "Source status",
    "Artifact status",
    "Immutable sources and licenses",
    "Local archival record",
    "License and artifact status",
    "License",
)
REFERENCE_HEADINGS = ("References", "Immutable references")
KNOWN_HEADINGS = set(
    SUMMARY_HEADINGS
    + WHY_HEADINGS
    + CRITERIA_HEADINGS
    + DISCRIMINATOR_HEADINGS
    + SCOPE_HEADINGS
    + PROVENANCE_HEADINGS
    + REFERENCE_HEADINGS
    + ("Evidence summary", "Evidence", "Known gaps")
)


def _sections(text: str) -> dict[str, str]:
    return {
        match.group("name").strip(): match.group("body").strip()
        for match in SECTION_RE.finditer(text)
    }


def _first(sections: dict[str, str], headings: tuple[str, ...]) -> str:
    return next(
        (
            sections[heading]
            for heading in headings
            if sections.get(heading, "").strip()
        ),
        "",
    )


def _combined(sections: dict[str, str], headings: tuple[str, ...]) -> str:
    bodies = [
        sections[heading].strip()
        for heading in headings
        if sections.get(heading, "").strip()
    ]
    return "\n\n".join(dict.fromkeys(bodies))


def _default_summary(task: TaskSpec) -> str:
    return (
        f"This dossier records the `{task.task_id}` task package. "
        "The scored prompt defines the reconstruction task when the task "
        "definition is ready."
    )


def _default_why() -> str:
    return (
        "The curator has not recorded a task-specific selection reason. "
        "Treat this omission as a curation gap. Do not infer dataset value "
        "from the curator status or from a bounded execution result."
    )


def _default_criteria(task_root: Path) -> str:
    prompt = task_root / "prompt.md"
    interface = task_root / "interface.yaml"
    if prompt.is_file():
        interface_text = (
            "`interface.yaml`"
            if interface.is_file()
            else "the observable declaration in `task.yaml`"
        )
        return (
            "The scored `prompt.md` is the authoritative natural-language "
            f"task definition. A candidate must implement {interface_text}. "
            "The machine-readable semantic contract and TLC configuration "
            "support validation. They do not add protocol behavior."
        )
    return (
        "This package does not yet contain a complete scored task definition. "
        "The curator must derive the criteria from the pinned source before "
        "the task can advance. Do not invent transitions, properties, or "
        "finite bounds to complete this section."
    )


def _default_discriminators() -> str:
    return (
        "The curator has not recorded task-specific near-miss semantics. "
        "Treat this omission as a curation gap. Machine evidence alone does "
        "not explain why the task discriminates between plausible models."
    )


def _default_scope(task: TaskSpec) -> str:
    if task.configurations:
        items = "\n".join(
            f"- `{config.kind}`: `{config.config}` with a "
            f"{config.timeout_seconds}-second timeout"
            + (
                f" and a {config.max_states}-state limit."
                if config.max_states is not None
                else "."
            )
            for config in task.configurations
        )
        return (
            "These configurations define machine-checking scopes. They do "
            "not change the protocol semantics.\n\n" + items
        )
    return (
        "The curator has not recorded task-specific finite scopes or "
        "abstraction assumptions. A bounded source execution is diagnostic "
        "evidence only. It does not define the protocol."
    )


def _generated_references(task: TaskSpec) -> str:
    if task.source is None:
        return (
            "- The task does not yet record an upstream source. See the "
            "[project source-admission policy]"
            "(https://github.com/runchaohan/TLA-AgentBench)."
        )
    repository = str(task.source.repository)
    revision = task.source.commit
    license_url = str(task.source.license.url)
    return "\n".join(
        (
            f"- [Pinned upstream repository]({repository}/tree/{revision})",
            f"- [Source license]({license_url})",
        )
    )


def _default_provenance(task: TaskSpec) -> str:
    if task.source is None:
        return (
            "The task does not yet record a pinned source and license. "
            "The source provenance property remains incomplete."
        )
    return (
        f"The package pins `{task.source.repository}` at revision "
        f"`{task.source.commit}`. The manifest records imported paths, "
        "hashes, and license data."
    )


def _evidence_block(task_root: Path, task: TaskSpec) -> str:
    observations = derive_properties(task_root, task)
    rows = [
        "| Property | State | Explanation |",
        "|---|---|---|",
    ]
    for name in PropertyName:
        observation = observations[name]
        reason = observation.reason.replace("|", "\\|")
        rows.append(
            f"| `{name.value}` | `{observation.state.value}` | {reason}. |"
        )
    return "\n".join(
        (RATIONALE_EVIDENCE_START, *rows, RATIONALE_EVIDENCE_END)
    )


def _gaps_block(task_root: Path, task: TaskSpec) -> str:
    observations = derive_properties(task_root, task)
    gaps = [
        f"- `{name.value}` is `{observation.state.value}`: "
        f"{observation.reason}."
        for name, observation in observations.items()
        if observation.state is not DatasetPropertyState.SATISFIED
    ]
    if not gaps:
        gaps = ["- The current dataset-property evidence has no recorded gap."]
    return "\n".join((RATIONALE_GAPS_START, *gaps, RATIONALE_GAPS_END))


def _replace_generated_blocks(text: str, task_root: Path, task: TaskSpec) -> str:
    headings = re.findall(r"^## ([^\n]+)\s*$", text, re.MULTILINE)
    if headings != list(RATIONALE_SECTIONS):
        return ""
    evidence = _evidence_block(task_root, task)
    gaps = _gaps_block(task_root, task)
    if not EVIDENCE_BLOCK_RE.search(text) or not GAPS_BLOCK_RE.search(text):
        return ""
    updated = EVIDENCE_BLOCK_RE.sub(evidence, text)
    return GAPS_BLOCK_RE.sub(gaps, updated)


def _render_migrated_rationale(
    current: str,
    task_root: Path,
    task: TaskSpec,
) -> str:
    sections = _sections(current)
    title_match = re.search(r"(?m)^# (?!#)(.+)$", current)
    title = (
        title_match.group(1).strip()
        if title_match
        else task.task_id.replace("-", " ").title()
    )

    summary = _first(sections, SUMMARY_HEADINGS) or _default_summary(task)
    why = _first(sections, WHY_HEADINGS) or _default_why()
    criteria = _first(sections, CRITERIA_HEADINGS) or _default_criteria(task_root)
    discriminators = (
        _first(sections, DISCRIMINATOR_HEADINGS)
        or _default_discriminators()
    )
    scope = _combined(sections, SCOPE_HEADINGS) or _default_scope(task)
    provenance = (
        _combined(sections, PROVENANCE_HEADINGS)
        or _default_provenance(task)
    )
    extras = [
        f"### Former section: {heading}\n\n{body}"
        for heading, body in sections.items()
        if heading not in KNOWN_HEADINGS and body
    ]
    if extras:
        provenance += "\n\n" + "\n\n".join(extras)
    references = (
        _combined(sections, REFERENCE_HEADINGS)
        or _generated_references(task)
    )

    criteria_body = "\n\n".join(
        (
            RATIONALE_CRITERIA_LABELS[0],
            criteria,
            RATIONALE_CRITERIA_LABELS[1],
            discriminators,
            RATIONALE_CRITERIA_LABELS[2],
            scope,
        )
    )
    evidence_body = "\n\n".join(
        (
            _evidence_block(task_root, task),
            RATIONALE_GAPS_LABEL,
            _gaps_block(task_root, task),
        )
    )
    provenance_body = "\n\n".join(
        (provenance, RATIONALE_REFERENCES_LABEL, references)
    )
    bodies = {
        "Summary": summary,
        "Why selected": why,
        "Criteria": criteria_body,
        "Evidence": evidence_body,
        "Provenance": provenance_body,
    }
    parts = [f"# {title}"]
    for heading in RATIONALE_SECTIONS:
        parts.extend((f"## {heading}", bodies[heading]))
    return "\n\n".join(parts).rstrip() + "\n"


def synchronized_text(manifest: Path) -> str:
    task_root = manifest.parent
    task = load_model(manifest, TaskSpec)
    rationale = task_root / "RATIONALE.md"
    current = rationale.read_text(encoding="utf-8") if rationale.is_file() else ""
    synchronized = _replace_generated_blocks(current, task_root, task)
    if synchronized:
        return synchronized.rstrip() + "\n"
    return _render_migrated_rationale(current, task_root, task)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    stale: list[Path] = []
    manifests = sorted((ROOT / "dataset" / "tasks").glob("*/task.yaml"))
    for manifest in manifests:
        rationale = manifest.parent / "RATIONALE.md"
        current = rationale.read_text(encoding="utf-8") if rationale.is_file() else ""
        rendered = synchronized_text(manifest)
        if rendered == current:
            continue
        stale.append(rationale)
        if not args.check:
            rationale.write_text(rendered, encoding="utf-8")
    if stale:
        relative = [path.relative_to(ROOT).as_posix() for path in stale]
        if args.check:
            print(
                "task rationales are stale:\n" + "\n".join(relative),
                file=sys.stderr,
            )
            return 1
        print(f"updated task rationales in {len(stale)} task packages")
    else:
        print("task rationales are current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
