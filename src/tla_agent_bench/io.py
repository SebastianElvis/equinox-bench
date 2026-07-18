from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


def load_data(path: Path) -> object:
    with path.open("r", encoding="utf-8") as stream:
        if path.suffix.lower() == ".json":
            return json.load(stream)
        return yaml.safe_load(stream)


def load_model(path: Path, model: type[ModelT]) -> ModelT:
    return model.model_validate(load_data(path))


def dump_json(value: BaseModel | dict | list, path: Path | None = None) -> str:
    payload = value.model_dump(mode="json") if isinstance(value, BaseModel) else value
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if path is not None:
        path.write_text(text, encoding="utf-8")
    return text


def directory_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"

