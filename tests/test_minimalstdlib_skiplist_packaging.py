from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "minimalstdlib-lockfree-skiplist-reclamation"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
REGISTRY_IDENTITY = (
    ROOT / "registry/declared-surface-minimalstdlib-skiplist-exact-config-v1.json"
)


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_identity_is_an_exact_promoted_registry_report() -> None:
    promoted = (PACKAGE / "exact-source-identity.json").read_bytes()
    assert promoted == REGISTRY_IDENTITY.read_bytes()
    payload = json.loads(promoted)
    assert payload["diagnostic_only"] is True
    assert payload["official_pass"] is None
    assert payload["execution"]["audited_exact_config_semantics"] is True
    assert [item["task_id"] for item in payload["tasks"]] == [TASK_ID]


def test_task_local_observable_interface_is_deterministic() -> None:
    module = load_script("build_observable_interface_audit.py")
    path, content = module.build_task_local_interface(TASK_ID)
    assert path == f"breadth-tasks/{TASK_ID}/observable-interface.yaml"
    assert (ROOT / path).read_bytes() == content

    interface = yaml.safe_load(content)
    assert interface["task_id"] == TASK_ID
    assert interface["generation"] == "fail_closed_prompt_surface_v1"
    assert {"Init", "Next", "Spec", "SpecFair", "SpecRemoveFair"}.issubset(
        interface["interface"]["operators"]
    )
    assert len(interface["symbol_evidence"]) == (
        len(interface["interface"]["actions"])
        + len(interface["interface"]["operators"])
    )
    prompt_evidence = next(
        item for item in interface["evidence_files"] if item["role"] == "prompt"
    )
    assert prompt_evidence["sha256"] == sha256(PACKAGE / "prompt.md")


def test_task_local_finite_dossier_is_deterministic_and_source_exact() -> None:
    module = load_script("build_finite_evaluation_dossiers.py")
    path, content = module.build_task_local_dossier(TASK_ID)
    assert path == f"breadth-tasks/{TASK_ID}/finite-evaluation-dossier.yaml"
    assert (ROOT / path).read_bytes() == content

    dossier = yaml.safe_load(content)
    assert dossier["evidence"]["gold_report"]["path"] == (
        f"breadth-tasks/{TASK_ID}/exact-source-identity.json"
    )
    assert dossier["claims"]["bounded_bidirectional_equivalence"] is True
    assert dossier["claims"]["official_benchmark_pass"] is None
    assert {
        direction["distinct_states"]
        for direction in dossier["execution"]["directions"].values()
    } == {12487}
    for artifact in dossier["upstream"]["artifact_files"]:
        assert sha256(ROOT / artifact["path"]) == artifact["sha256"]


def test_uncommitted_identity_promotion_requires_byte_identity() -> None:
    module = load_script("build_finite_evaluation_dossiers.py")
    paths = module.git_paths()
    exact = REGISTRY_IDENTITY.read_bytes()
    assert module.matching_committed_identity_reports(TASK_ID, exact, paths) == [
        "registry/declared-surface-minimalstdlib-skiplist-exact-config-v1.json"
    ]
    assert module.matching_committed_identity_reports(
        TASK_ID, exact + b"\n", paths
    ) == []
