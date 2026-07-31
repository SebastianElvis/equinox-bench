#!/usr/bin/env python3
"""Build the paper source inventory from the task source records.

The paper appendix must name every external project and every pinned revision
that a task package imports. A hand-written table would drift from the
manifests after one import, so this generator derives the tables from
`dataset/tasks/*/task.yaml` and `tlacurator sync --check` reports drift.

The generator writes LaTeX tables only. The appendix prose stays in
`paper/sections/appendix-sources.tex`.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from tla_agent_bench.io import load_model
from tla_agent_bench.models import TaskSpec

from .build_metadata import ROOT


OUTPUT = ROOT / "paper" / "tables" / "source-inventory.tex"

#: The table drops this prefix, and the caption states the rule once.
GITHUB_PREFIX = "https://github.com/"

#: One table cell holds at most this many revision characters per line. A
#: Git commit stays on one line. The one archive digest wraps to two lines.
REVISION_LINE = 40

#: A full Git commit hash. A revision of another length is not a commit.
GIT_COMMIT_LENGTH = 40

TEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


@dataclass(frozen=True, order=True)
class SourceRow:
    """One external project at one pinned revision."""

    sort_key: str
    name: str
    repository: str
    revision: str
    license_identifier: str
    task_count: int

    @property
    def revision_url(self) -> str | None:
        """Return the GitHub commit page of the revision, or None.

        A reader must reach the exact pinned tree from the paper. Only a
        GitHub repository has a commit page. The one published archive pins a
        SHA-256 rather than a commit, so it gets no link.
        """

        url = self.repository.rstrip("/")
        if not url.startswith(GITHUB_PREFIX):
            return None
        if len(self.revision) != GIT_COMMIT_LENGTH:
            return None
        return f"{url}/commit/{self.revision}"


def _display_name(repository: str) -> str:
    """Shorten a repository URL for the table.

    The caption states that a name without a host is a GitHub repository.
    """

    url = repository.rstrip("/")
    if url.startswith(GITHUB_PREFIX):
        return url[len(GITHUB_PREFIX) :]
    return url.removeprefix("https://").removeprefix("http://")


def _rows(counts: Counter[tuple[str, str, str]]) -> list[SourceRow]:
    rows = [
        SourceRow(
            sort_key=f"{_display_name(repository).lower()} {revision}",
            name=_display_name(repository),
            repository=repository,
            revision=revision,
            license_identifier=identifier,
            task_count=count,
        )
        for (repository, revision, identifier), count in counts.items()
    ]
    return sorted(rows)


def collect_sources(root: Path = ROOT) -> tuple[list[SourceRow], list[SourceRow]]:
    """Return the primary source rows and the shared module rows.

    A repository can appear at more than one revision. Each revision then
    becomes its own row, because a revision, not a repository, is what the
    benchmark pins.
    """

    primary: Counter[tuple[str, str, str]] = Counter()
    modules: Counter[tuple[str, str, str]] = Counter()
    manifests = sorted((root / "dataset" / "tasks").glob("*/task.yaml"))
    if not manifests:
        raise ValueError(f"no task manifest under {root / 'dataset' / 'tasks'}")
    for manifest in manifests:
        record = load_model(manifest, TaskSpec).source_record
        primary[
            (str(record.repository), record.commit, record.license.identifier)
        ] += 1
        for external in record.external_sources:
            modules[
                (
                    str(external.repository),
                    external.commit,
                    external.license.identifier,
                )
            ] += 1
    return _rows(primary), _rows(modules)


def _tex(text: str) -> str:
    return "".join(TEX_ESCAPES.get(character, character) for character in text)


def _revision_cell(row: SourceRow) -> str:
    """Set a revision in a typewriter cell, and wrap a long digest.

    A commit cell links to the GitHub commit page. `\\href` reads its URL with
    plain catcodes, so the URL stays raw while the printed revision keeps the
    TeX escapes.
    """

    lines = [
        f"\\texttt{{{_tex(row.revision[start : start + REVISION_LINE])}}}"
        for start in range(0, len(row.revision), REVISION_LINE)
    ]
    if len(lines) > 1:
        body = " \\\\ ".join(lines)
        return f"\\begin{{tabular}}[t]{{@{{}}l@{{}}}}{body}\\end{{tabular}}"
    url = row.revision_url
    if url is None:
        return lines[0]
    return f"\\href{{{url}}}{{{lines[0]}}}"


def _table(rows: list[SourceRow], caption: str, label: str) -> str:
    body = "\n".join(
        f"\\texttt{{{_tex(row.name)}}} & {_revision_cell(row)} & "
        f"{row.task_count} & \\texttt{{{_tex(row.license_identifier)}}} \\\\"
        for row in rows
    )
    return "\n".join(
        (
            "\\begin{table*}[p]",
            "\\centering",
            "\\scriptsize",
            "\\setlength{\\tabcolsep}{5pt}",
            "\\begin{tabular}{@{}llrl@{}}",
            "\\toprule",
            "Project & Pinned revision & Packages & License \\\\",
            "\\midrule",
            body,
            "\\bottomrule",
            "\\end{tabular}",
            f"\\caption{{{caption}}}",
            f"\\label{{{label}}}",
            "\\end{table*}",
        )
    )


def render_inventory(root: Path = ROOT) -> str:
    primary, modules = collect_sources(root)
    package_total = sum(row.task_count for row in primary)
    project_total = len({row.name for row in primary})
    revision_total = len({(row.name, row.revision) for row in primary})
    primary_caption = (
        f"Every source project and pinned revision behind the {package_total} "
        f"task packages. The benchmark imports {project_total} projects at "
        f"{revision_total} pinned revisions. A project name without a host is "
        "a GitHub repository. A 40-character revision is a Git commit, and it "
        "links to its GitHub commit page. The 64-character revision is the "
        "SHA-256 of a published archive, which has no commit and no link. "
        "One row holds one project, one revision, and one "
        "license identifier, so one revision takes two rows when its packages "
        f"record different license identifiers ({len(primary)} rows). The "
        "\\texttt{Packages} column counts the task packages that import the "
        "revision. Each task manifest also pins the imported file paths, a "
        "SHA-256 for each file, and the license URL."
    )
    module_caption = (
        "Shared TLA+ module libraries that task packages import in addition to "
        "their primary source. Each revision links to its GitHub commit page. "
        "The \\texttt{Packages} column counts the task "
        "packages that import the revision, so the counts overlap with "
        "Table~\\ref{tab:source-inventory}."
    )
    header = (
        "% Generated by `uv run tlacurator sync`. Do not edit by hand.\n"
        "% Source: dataset/tasks/*/task.yaml (source_record.repository,\n"
        "% source_record.commit, source_record.license.identifier, and\n"
        "% source_record.external_sources).\n"
    )
    tables = [
        _table(primary, primary_caption, "tab:source-inventory"),
        _table(modules, module_caption, "tab:source-modules"),
    ]
    return header + "\n\n".join(tables) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    rendered = render_inventory()
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
        ):
            print(
                f"the paper source inventory is stale: regenerate {args.output}",
                file=sys.stderr,
            )
            return 1
        print(f"the paper source inventory is current: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
