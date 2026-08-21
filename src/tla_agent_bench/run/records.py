"""The file contract between one generation run and every later evaluator.

A run record states what the agent did. The evaluation system writes it once and never
rewrites it, so it cannot also hold a verdict that a later pass recomputes.
Each evaluator writes its own record beside `run.json` instead:

    <run directory>/run.json
    <run directory>/eval/build-probe.json
    <run directory>/eval/behavior.json

Three properties follow from this layout. An evaluator that already wrote a
record does not run again, so a stopped batch resumes at file granularity. An
evaluator can run months after generation, because it reads only the saved
candidate. A record names the candidate digest that it scored, so a record
that does not match the saved candidate is stale, and a stale record is an
error rather than a silent wrong verdict.

This module holds no verdict meaning. A build probe is not behavior
validation, and neither one is a benchmark score, so every record here pins
`official_pass` and `behavior_score` to `None`.
"""

from __future__ import annotations

import json
import uuid
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal, Mapping

from ..io import directory_digest
from ..models import StrictModel

#: Evaluator records live in this directory inside one run directory.
EVAL_DIRNAME = "eval"


class EvalKind(StrEnum):
    """Stable file names for the evaluators that a batch can apply."""

    BUILD_PROBE = "build-probe"
    BEHAVIOR = "behavior"


class StaleEvaluation(ValueError):
    """An evaluator record does not match the saved candidate beside it."""


class EvalRecord(StrictModel):
    """One evaluator verdict for one saved candidate.

    `submission_sha256` is the digest of the candidate that this evaluator
    read. A reader compares it against the candidate on disk before it trusts
    the verdict.
    """

    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["task_agent_evaluation"] = "task_agent_evaluation"
    diagnostic_only: bool = True
    evaluator: EvalKind
    run_id: str
    task_id: str
    submission_sha256: str
    started_at: str
    finished_at: str
    duration_seconds: float
    status: Literal["completed", "evaluator_error"]
    evaluator_image: str | None = None
    tool_jar_sha256: str | None = None
    verdict: dict[str, Any] | None = None
    error: str | None = None
    official_pass: None = None
    behavior_score: None = None


def submission_digest(submission: Path) -> str:
    """Digest the saved candidate that an evaluator reads.

    A missing candidate is not an error here. The batch reports it as a
    skipped run, and the digest names the absence so a record written for an
    absent candidate cannot match a later real one.
    """

    if not submission.is_dir():
        return "sha256:absent"
    return directory_digest(submission, include_runtime_artifacts=True)


def submission_dir(run_dir: Path, record: Mapping[str, Any]) -> Path:
    """Locate the saved candidate that one run record describes.

    The run record names its workspace relative to the run directory. This
    reader refuses a value that is absent, of the wrong type, absolute, or
    that leaves the run directory. An evaluator reads and reports on whatever
    this returns, so an ambiguous record must stay an error instead of
    resolving to a plausible default.
    """

    workspace = record.get("workspace")
    if not isinstance(workspace, str) or not workspace:
        raise ValueError(f"run record does not name a workspace: {run_dir}")
    root = Path(workspace)
    if root.is_absolute():
        raise ValueError(f"run record workspace is not relative: {workspace}")
    resolved = (run_dir / root).resolve()
    try:
        resolved.relative_to(run_dir.resolve())
    except ValueError as exc:
        raise ValueError(
            f"run record workspace escapes the run directory: {workspace}"
        ) from exc
    return resolved / "submission"


def eval_directory(run_dir: Path) -> Path:
    return run_dir / EVAL_DIRNAME


def eval_record_path(run_dir: Path, evaluator: EvalKind) -> Path:
    return eval_directory(run_dir) / f"{evaluator.value}.json"


def write_eval_record(run_dir: Path, record: EvalRecord) -> Path:
    """Write one evaluator record so that a reader never sees a partial file.

    The write goes to a unique temporary name in the same directory and then
    renames. A stopped batch therefore leaves either no record or a complete
    one, and presence alone settles whether the evaluator already ran.
    """

    directory = eval_directory(run_dir)
    directory.mkdir(parents=True, exist_ok=True)
    final = eval_record_path(run_dir, record.evaluator)
    temporary = directory / f".{record.evaluator.value}.{uuid.uuid4().hex}.tmp"
    temporary.write_text(
        json.dumps(record.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(final)
    return final


def read_eval_record(run_dir: Path, evaluator: EvalKind) -> EvalRecord | None:
    """Read one evaluator record, or return `None` when it does not exist."""

    path = eval_record_path(run_dir, evaluator)
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"evaluator record is not a file: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid evaluator record {path}: {exc}") from exc
    try:
        return EvalRecord.model_validate(payload)
    except ValueError as exc:
        raise ValueError(f"invalid evaluator record schema {path}: {exc}") from exc


def read_eval_records(run_dir: Path) -> dict[str, dict[str, Any]]:
    """Read every evaluator record in one run directory, in stable order."""

    records: dict[str, dict[str, Any]] = {}
    for evaluator in EvalKind:
        record = read_eval_record(run_dir, evaluator)
        if record is not None:
            records[evaluator.value] = record.model_dump(mode="json")
    return records


def terminal_eval_record(
    run_dir: Path,
    evaluator: EvalKind,
    *,
    submission_sha256: str,
) -> EvalRecord | None:
    """Return the record that a batch may keep, or raise when it is stale.

    Only a completed record is terminal. An `evaluator_error` record states
    that the evaluation system failed, not that the candidate failed, so a later batch
    runs the evaluator again. Treating it as terminal would let one Docker
    outage suppress evaluation for a whole result tree, and the retry would
    then report success while evaluating nothing.

    A digest mismatch means the candidate changed after the evaluator ran.
    The evaluation system reports an error here: the operator must delete the record or
    pass `--refresh`, because silently keeping the old verdict would attach a
    wrong result to a different candidate.
    """

    record = read_eval_record(run_dir, evaluator)
    if record is None:
        return None
    if record.submission_sha256 != submission_sha256:
        raise StaleEvaluation(
            f"{evaluator.value} record for {record.run_id} scored a different "
            f"candidate; delete it or re-evaluate with --refresh"
        )
    if record.status != "completed":
        return None
    return record
