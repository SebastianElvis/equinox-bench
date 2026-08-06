from __future__ import annotations

import re
from pathlib import Path

from ..intake import PROMPT_READY_STATUSES, validate_intake_task
from ..interface import declared_interface
from ..io import load_model
from ..models import DeclaredInterface, InterfaceRecord, SubmissionManifest, TaskSpec
from ..tla.modules import STANDARD_MODULES
from ..task_package import README, TASK_INTERFACE, TASK_MANIFEST
from tla.signatures import parse_signature_parameters
from .rationale import validate_task_rationale

MODULE_RE = re.compile(r"^-{4,}\s*MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s*-{4,}", re.MULTILINE)
EXTENDS_RE = re.compile(r"^[ \t]*EXTENDS[ \t]+([A-Za-z0-9_, \t]+)$", re.MULTILINE)
INSTANCE_RE = re.compile(r"\bINSTANCE\s+([A-Za-z][A-Za-z0-9_]*)")
MAX_SUBMISSION_FILES = 64
MAX_SUBMISSION_BYTES = 2_000_000


class ValidationFailure(ValueError):
    pass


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


def validate_task_package(task_root: Path) -> TaskSpec:
    """Check that one published task package is safe and self-consistent.

    The scoring reference is the source module, so a package holds no
    private evaluator data. `scoring.behavior_reference` checks the behavior
    contract and the finite configuration, because only the evaluator reads them.
    """

    if not task_root.is_dir():
        raise ValidationFailure(f"task directory does not exist: {task_root}")
    _confined_files(task_root)
    manifest_path = task_root / TASK_MANIFEST
    if not manifest_path.is_file():
        raise ValidationFailure(f"{TASK_MANIFEST.as_posix()} is required")
    task = load_model(manifest_path, TaskSpec)
    prompt_path = task_root / task.prompt_path
    rationale_path = task_root / README
    interface_path = task_root / TASK_INTERFACE
    if interface_path.is_file():
        interface = load_model(interface_path, InterfaceRecord)
        if interface.task_id != task.task_id:
            raise ValidationFailure(
                "observable interface task ID differs from the manifest"
            )
    try:
        validate_task_rationale(rationale_path, task)
    except ValueError as exc:
        raise ValidationFailure(str(exc)) from exc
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
    return task


def required_interface_names(interface: DeclaredInterface) -> list[str]:
    """Return every public name a candidate module must define.

    An action and an operator carry a signature, so read the bare name from it.
    The order stays deterministic, because a failure message lists the names.
    """

    names = list(interface.constants) + list(interface.variables)
    names += [
        parse_signature_parameters(value)[0]
        for value in list(interface.actions) + list(interface.operators)
    ]
    return names


def validate_submission(task_root: Path, submission_root: Path) -> SubmissionManifest:
    """Check that one saved candidate is safe and declares the public names.

    The task package states its observable interface in one of two shapes, so
    read it through the one shared resolver. A package that declares no
    interface has no name list to check against, which stays an error.
    """

    if not submission_root.is_dir():
        raise ValidationFailure(f"submission directory does not exist: {submission_root}")
    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    interface = declared_interface(task_root)
    if interface is None:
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
    required_names = required_interface_names(interface)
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
    source_modules = {
        Path(record.local_path).stem
        for record in task.local_files
        if Path(record.local_path).suffix.lower() == ".tla"
    }
    if helper_modules.intersection(source_modules):
        # The evaluator mounts the source only after generation. A candidate
        # helper with the same module name makes SANY module resolution
        # ambiguous. This is a candidate package failure, not an evaluator
        # infrastructure failure. Keep the source module name private.
        raise ValidationFailure(
            "an auxiliary module collides with a private task module"
        )
    # The TLA+ standard library is always permitted. It carries no protocol
    # content, so an import of it cannot expose the source. A
    # candidate that writes Naturals where the source writes Integers makes a
    # style choice, not a protocol choice, and the evaluator compares behavior
    # rather than imports. `allowed_modules` names the extra non-standard
    # modules that one task permits.
    permitted_imports = (
        STANDARD_MODULES
        | set(task.allowed_modules)
        | helper_modules
        | {"Solution"}
    )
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
