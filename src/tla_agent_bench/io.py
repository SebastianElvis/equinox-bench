from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)

DIGEST_IGNORED_NAMES = {
    ".DS_Store",
    "__pycache__",
}


def _is_digest_artifact(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    return (
        any(part in DIGEST_IGNORED_NAMES for part in relative.parts)
        or path.suffix == ".pyc"
    )


def resolve_inside(root: Path, relative: str, *, label: str) -> Path:
    """Resolve a package-relative path, and refuse one that escapes the root."""

    resolved_root = root.resolve()
    resolved = (resolved_root / relative).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(f"{label} path escapes package root: {relative}") from exc
    return resolved


def sha256_file(path: Path) -> str:
    """Hash a file in chunks, so a large source file stays streamable."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_model(path: Path, model: type[ModelT]) -> ModelT:
    with path.open("r", encoding="utf-8") as stream:
        if path.suffix.lower() == ".json":
            data = json.load(stream)
        else:
            data = yaml.safe_load(stream)
    return model.model_validate(data)


def dump_json(value: BaseModel | dict | list, path: Path | None = None) -> str:
    payload = value.model_dump(mode="json") if isinstance(value, BaseModel) else value
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return text


def directory_digest(root: Path, *, include_runtime_artifacts: bool = False) -> str:
    """Digest one directory, with optional runtime artifact inclusion."""

    digest = hashlib.sha256()
    for path in sorted(
        p
        for p in root.rglob("*")
        if p.is_file()
        and (include_runtime_artifacts or not _is_digest_artifact(p, root))
    ):
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"
