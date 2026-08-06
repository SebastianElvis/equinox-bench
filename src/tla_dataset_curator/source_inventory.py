#!/usr/bin/env python3
"""Build the paper source inventory from the task source records.

The paper appendix must name every external project, every pinned revision,
and every task package that the benchmark derives from them. A hand-written
table would drift from the manifests after one import, so this generator
derives the tables from the task manifests and
`tlacurator sync --check` reports drift.

The generator writes three tables. The first two report one row for each
pinned revision. The third enumerates every task package under the project
that it comes from, so a reader can map a result back to a source.

The generator writes LaTeX tables only. The appendix prose stays in
`paper/sections/appendix-sources.tex`.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Sequence

from tla_agent_bench.io import load_model
from tla_agent_bench.models import (
    CATEGORY_LABELS,
    DatasetPropertyState,
    TaskSpec,
)
from tla_agent_bench.task_package import task_manifests

from .build_metadata import ROOT


OUTPUT = ROOT / "paper" / "tables" / "source-inventory.tex"

#: The table drops this prefix, and the caption states the rule once.
GITHUB_PREFIX = "https://github.com/"

#: One table cell holds at most this many revision characters per line. A
#: Git commit stays on one line. The one archive digest wraps to two lines.
REVISION_LINE = 40

#: A full Git commit hash. A revision of another length is not a commit.
GIT_COMMIT_LENGTH = 40

#: A float cannot break across pages, so the package table is emitted in
#: chunks. One chunk holds at most this many typeset lines, which is a project
#: heading or a task row. The values fill a full-width page at ``\scriptsize``.
#: The first chunk holds fewer lines, because it carries the long caption.
PACKAGE_TABLE_FIRST_LINES = 84
PACKAGE_TABLE_LINES = 90

#: The package table prints the domain in this short form.
DOMAIN_LABELS = {"distributed": "dist.", "concurrent": "conc."}

#: The composition table that the design section includes.
FAMILY_OUTPUT = ROOT / "paper" / "tables" / "task-families.tex"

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
    manifests = task_manifests(root / "dataset" / "tasks")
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


@dataclass(frozen=True, order=True)
class PackageRow:
    """One task package and the source that it comes from."""

    sort_key: tuple[str, str]
    task_id: str
    project: str
    root_module: str
    domain: str
    family: str
    scored: bool


def collect_packages(root: Path = ROOT) -> list[PackageRow]:
    """Return one row for each committed task package.

    The rows sort by project and then by task identifier, so the rendered
    table groups the packages under the project that supplies them.
    """

    manifests = task_manifests(root / "dataset" / "tasks")
    if not manifests:
        raise ValueError(f"no task manifest under {root / 'dataset' / 'tasks'}")
    rows = []
    for manifest in manifests:
        task = load_model(manifest, TaskSpec)
        project = _display_name(str(task.source_record.repository))
        rows.append(
            PackageRow(
                sort_key=(project.lower(), task.task_id),
                task_id=task.task_id,
                project=project,
                root_module=PurePosixPath(task.source_record.root).name,
                domain=str(task.domain),
                family=CATEGORY_LABELS[task.category],
                scored=(
                    task.dataset_properties.bounded_execution
                    is DatasetPropertyState.SATISFIED
                ),
            )
        )
    return sorted(rows)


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
            f"\\caption{{{caption}}}",
            f"\\label{{{label}}}",
            "\\scriptsize",
            "\\setlength{\\tabcolsep}{5pt}",
            "\\begin{tabular}{@{}llrl@{}}",
            "\\toprule",
            "Project & Pinned revision & Packages & License \\\\",
            "\\midrule",
            body,
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{table*}",
        )
    )


def _package_lines(rows: list[PackageRow]) -> list[str]:
    """Return the typeset lines of the package table, in order.

    A project heading precedes the packages that it supplies, so a reader sees
    the project once instead of once per package.
    """

    lines: list[str] = []
    project = None
    for row in rows:
        if row.project != project:
            project = row.project
            count = sum(1 for other in rows if other.project == project)
            packages = "package" if count == 1 else "packages"
            lines.append(
                "\\multicolumn{4}{@{}l@{}}{\\texttt{"
                f"{_tex(project)}"
                "}\\hfill\\textit{"
                f"{count} {packages}"
                "}} \\\\"
            )
        lines.append(
            f"\\quad \\texttt{{{_tex(row.task_id)}}} & "
            f"\\texttt{{{_tex(row.root_module)}}} & "
            f"{_tex(row.family)} & "
            f"{'yes' if row.scored else '---'} \\\\"
        )
    return lines


def _package_tables(rows: list[PackageRow]) -> list[str]:
    """Return the package table as one float for each page.

    A LaTeX float cannot break across pages, so the generator chunks the lines
    and gives every chunk its own float. Only the first chunk carries the label
    that the appendix prose cites.
    """

    lines = _package_lines(rows)
    # Use the fewest pages that the caps allow, then spread the lines evenly
    # over them. An even split avoids a final page that holds a few rows.
    pages = 1
    while PACKAGE_TABLE_FIRST_LINES + (pages - 1) * PACKAGE_TABLE_LINES < len(lines):
        pages += 1
    first = min(PACKAGE_TABLE_FIRST_LINES, -(-len(lines) // pages))
    chunks = [lines[:first]]
    rest = lines[first:]
    per_page = -(-len(rest) // (pages - 1)) if pages > 1 else 0
    if per_page:
        chunks.extend(
            rest[start : start + per_page] for start in range(0, len(rest), per_page)
        )
    scored = sum(1 for row in rows if row.scored)
    tables = []
    for index, chunk in enumerate(chunks):
        if index == 0:
            caption = (
                f"Every one of the {len(rows)} committed task packages, under "
                "the source project that supplies it. "
                "\\texttt{Root module} is the file name of the pinned root "
                "module; the task manifest records its full path, its "
                "SHA-256, and the paths and hashes of every dependency. "
                "\\texttt{Protocol family} is the family of "
                "Table~\\ref{tab:task-families}, which also fixes the "
                "domain. \\texttt{Scored} marks the "
                f"{scored} packages that satisfy bounded execution and "
                "therefore enter the score plan; a dash marks a package that "
                "stays in the collection with its recorded defect. "
                "Table~\\ref{tab:source-inventory} gives the pinned revision "
                "and the license of each project. The table continues over "
                f"{len(chunks)} pages."
            )
            label = "\\label{tab:task-inventory}"
        else:
            caption = (
                "Every committed task package, under the source project that "
                f"supplies it (continued, page {index + 1} of {len(chunks)})."
            )
            label = ""
        tables.append(
            "\n".join(
                part
                for part in (
                    "\\begin{table*}[p]",
                    "\\centering",
                    f"\\caption{{{caption}}}",
                    label,
                    "\\scriptsize",
                    "\\setlength{\\tabcolsep}{5pt}",
                    "\\renewcommand{\\arraystretch}{0.95}",
                    "\\begin{tabular}{@{}llll@{}}",
                    "\\toprule",
                    "Task package & Root module & Protocol family & Scored \\\\",
                    "\\midrule",
                    "\n".join(chunk),
                    "\\bottomrule",
                    "\\end{tabular}",
                    "\\end{table*}",
                )
                if part
            )
        )
    return tables


def render_families(rows: list[PackageRow]) -> str:
    """Return the dataset-composition table that the design section includes.

    The table reports the protocol families of the collection, so a reader
    sees how the tasks divide before any result reads a family.
    """

    order = list(CATEGORY_LABELS.values())
    committed = Counter(row.family for row in rows)
    scored = Counter(row.family for row in rows if row.scored)
    lines = [
        f"{_tex(family)} & {DOMAIN_LABELS[_family_domain(rows, family)]} & "
        f"{committed[family]} & {scored[family]} \\\\"
        for family in order
        if committed[family]
    ]
    caption = (
        f"The {len(lines)} protocol families of the collection. "
        "\\texttt{Domain} is \\texttt{dist.} for distributed and "
        "\\texttt{conc.} for concurrent; the family fixes it. "
        "\\texttt{Committed} counts every imported task package and "
        "\\texttt{Scored} the packages that satisfy bounded execution and "
        "enter the score plan. Table~\\ref{tab:task-inventory} names the "
        "family of every package."
    )
    return "\n".join(
        (
            "% Generated by `uv run tlacurator sync`. Do not edit by hand.",
            "% Source: dataset/tasks/*/hidden-eval-data/manifest.yaml",
            "% (category, domain, dataset_properties.bounded_execution).",
            "\\begin{table}[t]",
            "\\centering",
            f"\\caption{{{caption}}}",
            "\\label{tab:task-families}",
            "\\scriptsize",
            "\\setlength{\\tabcolsep}{4pt}",
            "\\begin{tabular}{@{}llrr@{}}",
            "\\toprule",
            "Protocol family & Domain & Committed & Scored \\\\",
            "\\midrule",
            "\n".join(lines),
            "\\midrule",
            f"Total & --- & {len(rows)} & {sum(scored.values())} \\\\",
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{table}",
        )
    ) + "\n"


def _family_domain(rows: list[PackageRow], family: str) -> str:
    domains = {row.domain for row in rows if row.family == family}
    if len(domains) != 1:
        raise ValueError(f"family {family} does not fix one domain")
    return domains.pop()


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
        "% Source: dataset/tasks/*/hidden-eval-data/manifest.yaml "
        "(task_id, domain,\n"
        "% dataset_properties.bounded_execution, source_record.repository,\n"
        "% source_record.commit, source_record.root,\n"
        "% source_record.license.identifier, and\n"
        "% source_record.external_sources).\n"
    )
    tables = [
        _table(primary, primary_caption, "tab:source-inventory"),
        _table(modules, module_caption, "tab:source-modules"),
        *_package_tables(collect_packages(root)),
    ]
    return header + "\n\n".join(tables) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--family-output", type=Path, default=FAMILY_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    rendered = render_inventory()
    families = render_families(collect_packages())
    if args.check:
        if (
            not args.output.is_file()
            or args.output.read_text(encoding="utf-8") != rendered
            or not args.family_output.is_file()
            or args.family_output.read_text(encoding="utf-8") != families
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
    args.family_output.write_text(families, encoding="utf-8")
    print(f"wrote {args.output} and {args.family_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
