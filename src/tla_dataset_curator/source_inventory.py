"""Collect the source inventory rows from the task source records.

The paper appendix must name every external project, every pinned revision,
and every task package that the benchmark derives from them. This module reads
that fact set out of the task manifests. It returns rows and renders nothing.

`data_analysis.inventory` turns the rows into the LaTeX tables under
`paper/tables/`. The curator produces dataset records; the paper analysis
produces paper artifacts.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import yaml

from tla_agent_bench.io import load_model
from tla_agent_bench.dataset import PropertyName, is_duplicate_lineage
from tla_agent_bench.models import (
    CATEGORY_LABELS,
    DatasetPropertyState,
    TaskSpec,
)
from tla_agent_bench.task_package import (
    BEHAVIOR_CONFIG,
    SOURCE_ADAPTER,
    task_manifests,
)
from .build_metadata import ROOT, derive_properties


#: The table drops this prefix, and the caption states the rule once.
GITHUB_PREFIX = "https://github.com/"

#: A full Git commit hash. A revision of another length is not a commit.
GIT_COMMIT_LENGTH = 40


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
    bounded: bool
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
        task_root = manifest.parent.parent
        properties = derive_properties(task_root, task)
        adapter_path = task_root / SOURCE_ADAPTER
        behavior_path = task_root / BEHAVIOR_CONFIG
        adapter = (
            yaml.safe_load(adapter_path.read_text(encoding="utf-8"))
            if adapter_path.is_file()
            else None
        )
        bounded = (
            properties[PropertyName.BOUNDED_EXECUTION].state
            is DatasetPropertyState.SATISFIED
        )
        source_ready = (
            properties[PropertyName.SOURCE_RECORD].state
            is DatasetPropertyState.SATISFIED
        )
        task_definition_ready = (
            properties[PropertyName.TASK_DEFINITION].state
            is DatasetPropertyState.SATISFIED
        )
        behavior_suitability_failed = (
            properties[PropertyName.BOUNDED_BEHAVIOR_COMPARISON].state
            is DatasetPropertyState.NOT_SATISFIED
        )
        scored = bool(
            source_ready
            and bounded
            and task_definition_ready
            and not behavior_suitability_failed
            and not is_duplicate_lineage(task, task_root.parent)
            and behavior_path.is_file()
            and isinstance(adapter, dict)
            and adapter.get("source_variables")
        )
        project = _display_name(str(task.source_record.repository))
        rows.append(
            PackageRow(
                sort_key=(project.lower(), task.task_id),
                task_id=task.task_id,
                project=project,
                root_module=PurePosixPath(task.source_record.root).name,
                domain=str(task.domain),
                family=CATEGORY_LABELS[task.category],
                bounded=bounded,
                scored=scored,
            )
        )
    return sorted(rows)
