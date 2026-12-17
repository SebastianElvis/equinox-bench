from __future__ import annotations

import re
from pathlib import Path

from ..intake import PROMPT_READY_STATUSES, validate_intake_task
from ..interface import declared_interface
from ..io import DIGEST_IGNORED_NAMES, load_model
from ..models import DeclaredInterface, InterfaceRecord, SubmissionManifest, TaskSpec
from ..tla.modules import (
    STANDARD_MODULES,
    declared_module_name,
    strip_comments_and_strings,
)
from ..task_package import README, TASK_FILES, TASK_INTERFACE, TASK_MANIFEST
from tla_toolkit.signatures import parse_signature_parameters
from .rationale import validate_task_rationale

#: Module names that the evaluator uses beside the auxiliary modules: the candidate
#: root, the interface module, and the wrappers of the behavior comparison.
EVALUATOR_MODULES = frozenset(
    {
        "Solution",
        "CandidateInterface",
        "BehaviorUpstreamToWrapper",
        "BehaviorWrapperToUpstream",
        "BehaviorUpstreamGraph",
        "BehaviorWrapperGraph",
    }
)
#: The constant cache of the comparison copies a module to a name with this suffix.
EVALUATOR_MODULE_SUFFIX = "TlaAgentBenchCache"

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


def _public_task_modules(task_root: Path, task: TaskSpec) -> dict[str, Path]:
    """Return the validated public TLA+ modules that a task supplies.

    A public module can duplicate an imported dependency. The two files must
    have the same bytes. This rule lets an agent use the dependency during
    generation without creating a second version of a private module.
    """

    public_root = task_root / TASK_FILES
    if not public_root.is_dir():
        return {}

    imported_by_filename: dict[str, list[Path]] = {}
    for record in task.local_files:
        if Path(record.local_path).suffix.lower() != ".tla":
            continue
        imported_by_filename.setdefault(Path(record.local_path).name, []).append(
            task_root / record.local_path
        )

    modules: dict[str, Path] = {}
    for path in sorted(public_root.rglob("*.tla")):
        module_name = declared_module_name(path.read_text(encoding="utf-8"))
        if module_name != path.stem:
            raise ValidationFailure(
                f"public task module must declare {path.stem}: {path}"
            )
        if module_name in modules:
            raise ValidationFailure(
                f"public task module name is ambiguous: {module_name}"
            )
        if module_name not in task.allowed_modules:
            raise ValidationFailure(
                f"public task module is absent from allowed_modules: {module_name}"
            )

        imported = imported_by_filename.get(path.name, [])
        if len(imported) > 1:
            raise ValidationFailure(
                f"imported task module name is ambiguous: {module_name}"
            )
        if imported and path.read_bytes() != imported[0].read_bytes():
            raise ValidationFailure(
                f"public task module differs from the imported module: {module_name}"
            )
        modules[module_name] = path
    return modules


def _imported_task_modules(
    task_root: Path,
    task: TaskSpec,
) -> dict[str, list[Path]]:
    """Group imported TLA+ files by their declared module name.

    A path or file stem does not establish a TLA+ module identity. The module
    header does. Keep all matches so that submission validation can reject an
    ambiguous private module name.
    """

    modules: dict[str, list[Path]] = {}
    for record in task.local_files:
        path = task_root / record.local_path
        if path.suffix.lower() != ".tla":
            continue
        module_name = declared_module_name(path.read_text(encoding="utf-8"))
        if module_name is not None:
            modules.setdefault(module_name, []).append(path)
    return modules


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
        load_model(interface_path, InterfaceRecord)
    try:
        validate_task_rationale(rationale_path, task)
    except ValueError as exc:
        raise ValidationFailure(str(exc)) from exc
    if task.curator_status in PROMPT_READY_STATUSES:
        if not prompt_path.is_file():
            raise ValidationFailure(f"missing task prompt: {task.prompt_path}")
    _public_task_modules(task_root, task)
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
    manifest_path = submission_root / "submission.json"
    if not manifest_path.is_file():
        raise ValidationFailure("submission.json is required")
    manifest = load_model(manifest_path, SubmissionManifest)
    ignored_declared = sorted(
        relative
        for relative in [*manifest.configurations, *manifest.auxiliary_files]
        if Path(relative).suffix.lower() == ".pyc"
        or any(
            part in DIGEST_IGNORED_NAMES
            for part in Path(relative).parts
        )
    )
    if ignored_declared:
        raise ValidationFailure(
            "submission uses reserved runtime artifact paths: "
            + ", ".join(ignored_declared)
        )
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
    helper_paths: dict[str, list[Path]] = {}
    for relative in manifest.auxiliary_files:
        path = submission_root / relative
        if path.suffix.lower() != ".tla":
            continue
        module_name = declared_module_name(path.read_text(encoding="utf-8"))
        if module_name != path.stem:
            raise ValidationFailure(
                "an auxiliary TLA+ file must declare its file name"
            )
        helper_paths.setdefault(module_name, []).append(path)
    if any(len(paths) != 1 for paths in helper_paths.values()):
        raise ValidationFailure("an auxiliary module name is ambiguous")
    helper_modules = set(helper_paths)
    source_modules = _imported_task_modules(task_root, task)
    private_collisions = helper_modules.intersection(source_modules)
    standard_collisions = helper_modules.intersection(STANDARD_MODULES)
    invalid_collisions = {
        module
        for module in private_collisions
        if len(source_modules[module]) != 1
        or helper_paths[module][0].read_bytes()
        != source_modules[module][0].read_bytes()
    }
    if invalid_collisions:
        # The evaluator mounts the source only after generation. A candidate
        # helper with the same module name makes SANY module resolution unsafe
        # unless it is the one exact imported module. This is a candidate
        # package failure, not an evaluator infrastructure failure. Keep the
        # source module name private.
        raise ValidationFailure(
            "an auxiliary module collides with a private task module"
        )
    if standard_collisions:
        raise ValidationFailure(
            "an auxiliary module collides with a reserved module"
        )
    # A collision with one of these names can end as an evaluator error, not as
    # a candidate failure.
    if any(
        name in EVALUATOR_MODULES or name.endswith(EVALUATOR_MODULE_SUFFIX)
        for name in helper_modules
    ):
        raise ValidationFailure(
            "an auxiliary module collides with an evaluator module"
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
        # A comment is not an import. Community modules write "INSTANCE
        # when ..." in a comment, and a comment can also hide a real EXTENDS.
        module_text = strip_comments_and_strings(path.read_text(encoding="utf-8"))
        for block in EXTENDS_RE.findall(module_text):
            imported.update(name for name in re.split(r"[,\s]+", block) if name)
        imported.update(INSTANCE_RE.findall(module_text))
    forbidden_imports = sorted(imported - permitted_imports)
    if forbidden_imports:
        raise ValidationFailure(
            f"modules outside the task allowlist: {', '.join(forbidden_imports)}"
        )
    return manifest
