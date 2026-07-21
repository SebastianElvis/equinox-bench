from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/discover_github_tla_repositories.py"


def load_module():
    spec = importlib.util.spec_from_file_location("github_discovery", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_discovery_merges_repository_and_code_results(monkeypatch) -> None:
    module = load_module()

    def fake_run(command: list[str]):
        search = next(item for item in module.SEARCHES if item["command"] == command[: len(item["command"])])
        if search["kind"] == "repository":
            return [{"fullName": "org/model"}]
        if search["id"] == "tla_module_files":
            return [
                {
                    "repository": {"nameWithOwner": "org/model"},
                    "path": "spec/Model.tla",
                },
                {
                    "repository": {"nameWithOwner": "large/project"},
                    "path": "formal/Protocol.tla",
                },
            ]
        return [
            {
                "repository": {"nameWithOwner": "large/project"},
                "path": "formal/Protocol.cfg",
            }
        ]

    monkeypatch.setattr(module, "run_json", fake_run)
    result = module.discover(limit=20, generated_at="2026-07-21")

    assert result["summary"] == {
        "repositories_discovered": 2,
        "repositories_admitted": 0,
        "searches_completed": 5,
        "searches_failed": 0,
    }
    records = {item["repository"]: item for item in result["repositories"]}
    assert set(records) == {"large/project", "org/model"}
    assert records["large/project"]["matched_paths"] == [
        "formal/Protocol.cfg",
        "formal/Protocol.tla",
    ]
    assert records["org/model"]["status"] == "discovered_not_admitted"


def test_discovery_records_failed_search_and_keeps_other_results(monkeypatch) -> None:
    module = load_module()

    def fake_run(command: list[str]):
        if command[:4] == ["gh", "search", "code", "PROPERTY"]:
            raise module.SearchFailed("HTTP 403: API rate limit exceeded")
        if command[:3] == ["gh", "search", "repos"]:
            return [{"fullName": "org/model"}]
        return []

    monkeypatch.setattr(module, "run_json", fake_run)
    result = module.discover(limit=20, generated_at="2026-07-21")

    assert result["summary"]["repositories_discovered"] == 1
    assert result["summary"]["searches_completed"] == 4
    assert result["summary"]["searches_failed"] == 1
    failed = next(item for item in result["searches"] if item["status"] == "failed")
    assert failed["id"] == "tlc_property_configs"
    assert failed["error"] == "HTTP 403: API rate limit exceeded"


@pytest.mark.parametrize("limit", [0, 1001])
def test_discovery_rejects_invalid_limit(limit: int) -> None:
    with pytest.raises(ValueError, match="between 1 and 1000"):
        load_module().discover(limit=limit, generated_at="2026-07-21")
