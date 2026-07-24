from __future__ import annotations

import re
from pathlib import Path

from .intake import PROMPT_READY_STATUSES, validate_intake_task
from .io import load_model
from .models import (
    FairnessLassoCorpus,
    Gate,
    InterfaceArtifact,
    PrivateTaskSpec,
    SubmissionManifest,
    TaskSpec,
)
from .mutations import MutantCorpus
from .traces import TraceCorpus

MODULE_RE = re.compile(r"^-{4,}\s*MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s*-{4,}", re.MULTILINE)
EXTENDS_RE = re.compile(r"^[ \t]*EXTENDS[ \t]+([A-Za-z0-9_, \t]+)$", re.MULTILINE)
INSTANCE_RE = re.compile(r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)")
MAX_SUBMISSION_FILES = 64
MAX_SUBMISSION_BYTES = 2_000_000
RATIONALE_SECTIONS = (
    "Summary",
    "Why selected",
    "Criteria",
    "Records",
    "Source record",
)
RATIONALE_CRITERIA_LABELS = (
    "**Required behavior.**",
    "**Semantic discriminators.**",
    "**Scope and assumptions.**",
)
RATIONALE_GAPS_LABEL = "**Known gaps.**"
RATIONALE_REFERENCES_LABEL = "**References.**"
REFERENCE_LINK_RE = re.compile(r"https://[^\s)>]+")
RATIONALE_RECORD_ROW_RE = re.compile(
    r"^\|\s*`(?P<property>[a-z_]+)`\s*"
    r"\|\s*`(?P<state>satisfied|not_satisfied|unknown)`\s*\|",
    re.MULTILINE,
)
RATIONALE_RECORDS_START = "<!-- tlacurator:records:start -->"
RATIONALE_RECORDS_END = "<!-- tlacurator:records:end -->"
RATIONALE_GAPS_START = "<!-- tlacurator:gaps:start -->"
RATIONALE_GAPS_END = "<!-- tlacurator:gaps:end -->"
RATIONALE_RECORDS_HEADER = (
    "| Property | State | Explanation |\n"
    "|---|---|---|"
)
PLUSCAL_ALGORITHM_RE = re.compile(
    r"--\s*(?:fair\s+)?algorithm\s+[A-Za-z][A-Za-z0-9_]*\s*\{",
    re.MULTILINE,
)


class ValidationFailure(ValueError):
    pass


def _contains_pluscal_algorithm(source: str) -> bool:
    """Recognize a PlusCal marker only while inside a TLA+ block comment.

    PlusCal is embedded in ``(* ... *)``. Merely mentioning ``--algorithm`` in
    an ordinary TLA+ string or definition must not make a direct model eligible
    for PlusCal mode. The translator remains the authoritative grammar check.
    """

    depth = 0
    index = 0
    while index < len(source):
        if source.startswith("(*", index):
            depth += 1
            index += 2
            continue
        if source.startswith("*)", index):
            depth = max(0, depth - 1)
            index += 2
            continue
        if depth and PLUSCAL_ALGORITHM_RE.match(source, index):
            return True
        index += 1
    return False


def _validate_task_rationale(path: Path, task: TaskSpec) -> None:
    if not path.is_file():
        raise ValidationFailure("RATIONALE.md is required")
    text = path.read_text(encoding="utf-8")
    if len(text.strip()) < 300:
        raise ValidationFailure("RATIONALE.md must contain at least 300 characters")
    headings = re.findall(r"^## ([^\n]+)\s*$", text, re.MULTILINE)
    if headings != list(RATIONALE_SECTIONS):
        raise ValidationFailure(
            "RATIONALE.md must use the fixed section order: "
            + ", ".join(RATIONALE_SECTIONS)
        )
    if len(re.findall(r"^# (?!#).+$", text, re.MULTILINE)) != 1:
        raise ValidationFailure("RATIONALE.md must contain exactly one title")
    criteria = re.split(
        r"^## Criteria\s*$",
        text,
        maxsplit=1,
        flags=re.MULTILINE,
    )[1].split("\n## Records", maxsplit=1)[0]
    label_positions = [criteria.find(label) for label in RATIONALE_CRITERIA_LABELS]
    if (
        any(criteria.count(label) != 1 for label in RATIONALE_CRITERIA_LABELS)
        or label_positions != sorted(label_positions)
    ):
        raise ValidationFailure(
            "RATIONALE.md Criteria must use the fixed presentation labels"
        )
    records = re.split(
        r"^## Records\s*$",
        text,
        maxsplit=1,
        flags=re.MULTILINE,
    )[1].split("\n## Source record", maxsplit=1)[0]
    if RATIONALE_GAPS_LABEL not in records:
        raise ValidationFailure(
            "RATIONALE.md Records must contain the Known gaps label"
        )
    source_record = re.split(
        r"^## Source record\s*$",
        text,
        maxsplit=1,
        flags=re.MULTILINE,
    )[1]
    references = source_record.split(RATIONALE_REFERENCES_LABEL, maxsplit=1)
    if len(references) != 2 or not REFERENCE_LINK_RE.search(references[1]):
        raise ValidationFailure(
            "RATIONALE.md References must contain at least one HTTPS source link"
        )
    for marker in (
        RATIONALE_RECORDS_START,
        RATIONALE_RECORDS_END,
        RATIONALE_GAPS_START,
        RATIONALE_GAPS_END,
    ):
        if text.count(marker) != 1:
            raise ValidationFailure(
                f"RATIONALE.md must contain exactly one {marker} marker"
            )
    records_block = text.split(RATIONALE_RECORDS_START, maxsplit=1)[1].split(
        RATIONALE_RECORDS_END,
        maxsplit=1,
    )[0]
    if records_block.strip().count(RATIONALE_RECORDS_HEADER) != 1:
        raise ValidationFailure(
            "RATIONALE.md Records must use the fixed property table"
        )
    matches = list(RATIONALE_RECORD_ROW_RE.finditer(records_block))
    rows = {
        match.group("property"): match.group("state")
        for match in matches
    }
    declared = task.dataset_properties.model_dump(mode="json")
    if (
        [match.group("property") for match in matches] != list(declared)
        or rows != declared
    ):
        raise ValidationFailure(
            "RATIONALE.md Records summary differs from task.yaml "
            "dataset_properties"
        )


def _confined_files(root: Path) -> list[Path]:
    resolved = root.resolve()
    files: list[Path] = []
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValidationFailure(f"symbolic links are not allowed: {path}")
        if path.is_file():
            try:
                path.resolve().relative_to(resolved)
            except ValueError as exc:
                raise ValidationFailure(f"path escapes package: {path}") from exc
            files.append(path)
    return files


def _validate_development_records(
    task_root: Path,
    task: TaskSpec,
    checks: PrivateTaskSpec,
    *,
    require_records: bool,
) -> None:
    """Check the records in an audited development package.

    Development tasks may still be early fixtures with no retained corpus.
    Once either corpus file exists, however, both are required and their
    declared counts and machine records must be internally consistent.
    """

    trace_path = task_root / "evaluator" / "traces.yaml"
    mutant_path = task_root / "evaluator" / "mutants.yaml"
    if not trace_path.exists() and not mutant_path.exists():
        return
    if not trace_path.is_file() or not mutant_path.is_file():
        raise ValidationFailure(
            "development records require both traces.yaml and mutants.yaml"
        )
    traces = load_model(trace_path, TraceCorpus)
    mutants = load_model(mutant_path, MutantCorpus)
    if traces.task_id != task.task_id or mutants.task_id != task.task_id:
        raise ValidationFailure("evaluator record task IDs differ from task.yaml")
    positive = sum(witness.kind == "positive" for witness in traces.witnesses)
    negative = sum(witness.kind == "negative" for witness in traces.witnesses)
    if positive != checks.positive_trace_count or negative != checks.negative_trace_count:
        raise ValidationFailure("declared trace counts do not match traces.yaml")
    if len(mutants.mutants) < checks.minimum_mutants:
        raise ValidationFailure("retained mutant count is below minimum_mutants")
    if require_records and not all(
        witness.machine_validated and witness.audit_result_digest
        for witness in traces.witnesses
    ):
        raise ValidationFailure("every retained trace must have a machine audit record")
    if require_records and not all(
        mutant.machine_distinguished and mutant.audit_result_digest
        for mutant in mutants.mutants
    ):
        raise ValidationFailure("every retained mutant must have a machine audit record")

    witness_ids = [witness.witness_id for witness in traces.witnesses]
    if len(witness_ids) != len(set(witness_ids)):
        raise ValidationFailure("trace witness IDs must be unique")
    actions = {
        action.name: len(action.parameters)
        for action in task.observable.actions
    }
    variables = {variable.name for variable in task.observable.variables}
    config_kinds = {config.kind for config in task.configurations}
    for witness in traces.witnesses:
        if witness.config not in config_kinds:
            raise ValidationFailure(
                f"trace {witness.witness_id} references an unavailable config kind"
            )
        for step in witness.steps:
            if step.action not in actions:
                raise ValidationFailure(
                    f"trace {witness.witness_id} references unknown action {step.action}"
                )
            if len(step.arguments) != actions[step.action]:
                raise ValidationFailure(
                    f"trace {witness.witness_id} gives {step.action} the wrong arity"
                )
            if set(step.post) - variables:
                raise ValidationFailure(
                    f"trace {witness.witness_id} constrains unknown observable variables"
                )

    if task.has_liveness:
        lasso_path = task_root / "evaluator" / "fairness-lassos.yaml"
        if not lasso_path.is_file():
            raise ValidationFailure(
                "development liveness records require fairness-lassos.yaml"
            )
        lassos = load_model(lasso_path, FairnessLassoCorpus)
        if lassos.task_id != task.task_id:
            raise ValidationFailure("fairness lasso task ID differs from task.yaml")
        if len(lassos.cases) != checks.fairness_lasso_count:
            raise ValidationFailure("declared fairness/lasso count does not match records")
        configured_ids = {check.id for check in checks.checks}
        if any(
            case.check_id not in configured_ids
            and not case.check_id.startswith("curation-")
            for case in lassos.cases
        ):
            raise ValidationFailure("fairness/lasso case references an unknown check")


def validate_task_package(
    task_root: Path,
    require_private: bool = False,
    *,
    require_records: bool = True,
) -> TaskSpec:
    if not task_root.is_dir():
        raise ValidationFailure(f"task directory does not exist: {task_root}")
    _confined_files(task_root)
    manifest_path = task_root / "task.yaml"
    if not manifest_path.is_file():
        raise ValidationFailure("task.yaml is required")
    task = load_model(manifest_path, TaskSpec)
    prompt_path = task_root / task.prompt_path
    rationale_path = task_root / "RATIONALE.md"
    interface_path = task_root / "interface.yaml"
    if interface_path.is_file():
        interface = load_model(interface_path, InterfaceArtifact)
        if interface.task_id != task.task_id:
            raise ValidationFailure(
                "observable interface task ID differs from task.yaml"
            )
    if not rationale_path.is_file():
        raise ValidationFailure("RATIONALE.md is required")
    _validate_task_rationale(rationale_path, task)
    if task.curator_status in PROMPT_READY_STATUSES:
        if not prompt_path.is_file():
            raise ValidationFailure(f"missing task prompt: {task.prompt_path}")
    try:
        validate_intake_task(manifest_path, package_root=task_root)
    except ValueError as exc:
        raise ValidationFailure(str(exc)) from exc
    for config in task.configurations:
        path = task_root / config.config
        if not path.is_file():
            raise ValidationFailure(f"missing task configuration: {config.config}")
    if require_private:
        private_manifest = task_root / "evaluator" / "checks.yaml"
        if not private_manifest.is_file():
            raise ValidationFailure("evaluator/checks.yaml is required")
        checks = load_model(private_manifest, PrivateTaskSpec)
        if checks.task_id != task.task_id:
            raise ValidationFailure("public and private task IDs differ")
        for check in checks.checks:
            if not (task_root / "evaluator" / check.module).is_file():
                raise ValidationFailure(f"missing check module: {check.module}")
            if check.config and not (task_root / "evaluator" / check.config).is_file():
                raise ValidationFailure(f"missing check config: {check.config}")
        configured_gates = {check.gate for check in checks.checks}
        required_gates = set(Gate) - {Gate.PACKAGE_BUILD}
        missing_gates = required_gates - configured_gates
        if missing_gates:
            names = ", ".join(sorted(gate.value for gate in missing_gates))
            raise ValidationFailure(
                f"private package omits mandatory gates: {names}"
            )
        _validate_development_records(
            task_root,
            task,
            checks,
            require_records=require_records,
        )
    return task


def validate_submission(task: TaskSpec, submission_root: Path) -> SubmissionManifest:
    if not submission_root.is_dir():
        raise ValidationFailure(f"submission directory does not exist: {submission_root}")
    if task.observable is None:
        raise ValidationFailure(
            "submission validation requires a curated observable interface"
        )
    files = _confined_files(submission_root)
    if len(files) > MAX_SUBMISSION_FILES:
        raise ValidationFailure(f"submission contains more than {MAX_SUBMISSION_FILES} files")
    if sum(path.stat().st_size for path in files) > MAX_SUBMISSION_BYTES:
        raise ValidationFailure("submission exceeds 2 MB")
    allowed_suffixes = {".tla", ".cfg", ".json"}
    bad = [path.name for path in files if path.suffix.lower() not in allowed_suffixes]
    if bad:
        raise ValidationFailure(f"unsupported submission files: {', '.join(sorted(bad))}")
    manifest_path = submission_root / "submission.json"
    if not manifest_path.is_file():
        raise ValidationFailure("submission.json is required")
    manifest = load_model(manifest_path, SubmissionManifest)
    if manifest.entry_module != "Solution":
        raise ValidationFailure("entry_module must be Solution")
    module_path = submission_root / "Solution.tla"
    if not module_path.is_file():
        raise ValidationFailure("Solution.tla is required")
    text = module_path.read_text(encoding="utf-8")
    match = MODULE_RE.search(text)
    if not match or match.group(1) != "Solution":
        raise ValidationFailure("Solution.tla must declare module Solution")
    if (
        manifest.mode.value == "pluscal"
        and not _contains_pluscal_algorithm(text)
    ):
        raise ValidationFailure(
            "pluscal mode requires a PlusCal --algorithm or --fair algorithm block"
        )
    required_names = (
        [x.name for x in task.observable.variables]
        + [x.name for x in task.observable.actions]
        + task.observable.required_operators
    )
    missing = [name for name in required_names if not re.search(rf"\b{re.escape(name)}\b", text)]
    if missing:
        raise ValidationFailure(f"required interface identifiers missing: {', '.join(missing)}")
    declared = {"Solution.tla", "submission.json", *manifest.configurations, *manifest.auxiliary_files}
    actual = {path.relative_to(submission_root).as_posix() for path in files}
    undeclared = sorted(actual - declared)
    if undeclared:
        raise ValidationFailure(f"undeclared files: {', '.join(undeclared)}")
    for relative in declared:
        if not (submission_root / relative).is_file():
            raise ValidationFailure(f"declared file is missing: {relative}")
    helper_modules = {
        Path(relative).stem
        for relative in manifest.auxiliary_files
        if Path(relative).suffix.lower() == ".tla"
    }
    permitted_imports = set(task.allowed_modules) | helper_modules | {"Solution"}
    imported: set[str] = set()
    for path in files:
        if path.suffix.lower() != ".tla":
            continue
        module_text = path.read_text(encoding="utf-8")
        for block in EXTENDS_RE.findall(module_text):
            imported.update(name for name in re.split(r"[,\s]+", block) if name)
        imported.update(INSTANCE_RE.findall(module_text))
    forbidden_imports = sorted(imported - permitted_imports)
    if forbidden_imports:
        raise ValidationFailure(
            f"modules outside the task allowlist: {', '.join(forbidden_imports)}"
        )
    return manifest
