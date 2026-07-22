from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/promote_existing_contract_exact_identity.py"
REPORT = ROOT / "registry/declared-surface-asyncio-lock-cancel-holder-exact-config-v1.json"
TASK_ID = "asyncio-lock-cancel-holder-bug"
IDENTITY = ROOT / "breadth-tasks" / TASK_ID / "exact-source-identity.json"


def load_module():
    spec = importlib.util.spec_from_file_location("existing_identity_promoter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_asyncio_identity_is_the_committed_exact_report() -> None:
    assert IDENTITY.read_bytes() == REPORT.read_bytes()
    task = json.loads(IDENTITY.read_text(encoding="utf-8"))["tasks"][0]
    assert task["task_id"] == TASK_ID
    assert task["semantic_pass"] is True
    assert task["official_pass"] is None
    assert {item["verdict"] for item in task["directions"].values()} == {"pass"}


def test_promoter_rejects_unsafe_report_paths() -> None:
    module = load_module()
    for raw in ("../report.json", "/tmp/report.json", "docs/report.json"):
        with pytest.raises(ValueError, match="registry JSON"):
            module.safe_registry_report(raw)
