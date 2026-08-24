from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.tla.probe import (
    TLAPLUS_TOOLS_SHA256,
    _required_api_diagnostic,
    _required_action_reachability,
    diagnose_task_candidate,
    smoke_task,
)
from tla_agent_bench.io import load_model
from tla_agent_bench.models import ProcessResult, TaskSpec
from tla_toolkit.toolchain import ACTION_COVERAGE_RE, parse_action_counts


class FakeToolchain:
    def __init__(
        self,
        jar: Path,
        *,
        fail_tlc: bool = False,
        fail_sany_modules: set[str] | None = None,
        echo_paths: bool = False,
    ) -> None:
        self.jar = jar
        self.fail_tlc = fail_tlc
        self.fail_sany_modules = fail_sany_modules or set()
        self.echo_paths = echo_paths
        self.calls: list[tuple[str, str, int, int | None]] = []
        self.coverage_calls: list[bool] = []
        self.deadlock_check_calls: list[bool] = []

    def sany(self, module: str, cwd: Path, timeout: int = 60) -> ProcessResult:
        assert (cwd / module).is_file()
        self.calls.append(("sany", module, timeout, None))
        return ProcessResult(
            command=["fake-sany", module],
            exit_code=1 if module in self.fail_sany_modules else 0,
            duration_seconds=0.1,
            stdout=f"Parsing file {cwd / module}" if self.echo_paths else "parse ok",
        )

    def tlc(
        self,
        module: str,
        cwd: Path,
        config: str | None,
        timeout: int,
        workers: int = 1,
        coverage: bool = False,
        check_deadlocks: bool = True,
        **_: object,
    ) -> ProcessResult:
        assert (cwd / module).is_file()
        assert config is not None and (cwd / config).is_file()
        self.calls.append(("tlc", config, timeout, workers))
        self.coverage_calls.append(coverage)
        self.deadlock_check_calls.append(check_deadlocks)
        if self.echo_paths:
            stdout = f"Running {cwd / module} in {cwd}"
        else:
            stdout = "failure" if self.fail_tlc else "ok"
        return ProcessResult(
            command=["fake-tlc", module],
            exit_code=1 if self.fail_tlc else 0,
            duration_seconds=0.2,
            stdout=stdout,
            states_found=7,
            distinct_states=5,
        )


def test_action_coverage_accepts_upstream_and_candidate_modules() -> None:
    output = "\n".join(
        (
            "<Send line 10, col 1 to line 12, col 8 of module Protocol>: 3:7",
            "<Receive line 20, col 1 to line 22, col 8 of module Solution>: 4:9",
        )
    )

    assert ACTION_COVERAGE_RE.findall(output) == [
        ("Send", "7"),
        ("Receive", "9"),
    ]


def test_required_action_reachability_unions_successful_configs() -> None:
    result = _required_action_reachability(
        {
            "available": True,
            "passed": True,
            "required_actions": ["Receive", "Send"],
        },
        [
            {"passed": True, "exhaustive": True, "action_counts": {"Send": 3}},
            {"passed": True, "exhaustive": True, "action_counts": {"Receive": 4}},
            {"passed": False, "action_counts": {}},
        ],
    )

    assert result == {
        "available": True,
        "passed": True,
        "reason": None,
        "required_actions": ["Receive", "Send"],
        "observed_counts": {"Receive": 4, "Send": 3},
        "missing_actions": [],
        "unreported_actions": [],
    }


def test_required_action_reachability_reports_zero_count_actions() -> None:
    result = _required_action_reachability(
        {
            "available": True,
            "passed": True,
            "required_actions": ["Receive", "Send"],
        },
        [{"passed": True, "exhaustive": True, "action_counts": {"Receive": 0, "Send": 8}}],
    )

    assert result["passed"] is False
    assert result["reason"] == "required_actions_not_observed"
    assert result["missing_actions"] == ["Receive"]
    assert result["unreported_actions"] == []


def test_required_action_reachability_separates_unreported_from_zero() -> None:
    """TLC reports no coverage line for a name that is not a leaf action.

    `Philosopher(self) == Loop(self) \\/ Think(self)` disjoins other actions, so
    TLC reports the leaves and never reports the name. That is an unmeasured
    action, not an unreachable one.
    """

    result = _required_action_reachability(
        {
            "available": True,
            "passed": True,
            "required_actions": ["Loop", "Philosopher", "Think"],
        },
        [{"passed": True, "exhaustive": True, "action_counts": {"Loop": 317, "Think": 9}}],
    )

    assert result["passed"] is None
    assert result["reason"] == "required_actions_not_reported"
    assert result["missing_actions"] == []
    assert result["unreported_actions"] == ["Philosopher"]


def test_required_action_reachability_prefers_a_measured_failure() -> None:
    result = _required_action_reachability(
        {
            "available": True,
            "passed": True,
            "required_actions": ["Loop", "Philosopher", "Think"],
        },
        [{"passed": True, "exhaustive": True, "action_counts": {"Loop": 317, "Think": 0}}],
    )

    assert result["passed"] is False
    assert result["reason"] == "required_actions_not_observed"
    assert result["missing_actions"] == ["Think"]
    assert result["unreported_actions"] == ["Philosopher"]


def test_action_coverage_drops_the_anonymous_tlc_label() -> None:
    """TLC cannot name a sub-action that an INSTANCE statement supplies.

    It prints one line under the reserved label `Action`. That label is not an
    action name, so it must not become a count.
    """

    output = "\n".join(
        (
            "<Init line 13, col 1 to line 13, col 4 of module Barrier>: 1:1",
            "<Action line 20, col 1 to line 20, col 16 of module APBarrier>: 63:193",
        )
    )

    assert parse_action_counts(output) == {"Init": 1}

def _make_pinned_jar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test jar")
    monkeypatch.setattr(
        "tla_agent_bench.tla.probe.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"test jar").hexdigest(),
    )
    return jar


def _package(
    tmp_path: Path,
    *,
    configs: bool = True,
    status: str = "source_validated",
    check_deadlocks: bool = True,
) -> Path:
    package = tmp_path / "task"
    source_text = package / "upstream/spec"
    source_text.mkdir(parents=True)
    (package / "task-input").mkdir()
    (package / "hidden-eval-data").mkdir()
    root = b"---- MODULE Protocol ----\nEXTENDS Helper\n====\n"
    helper = b"---- MODULE Helper ----\n====\n"
    config = b"SPECIFICATION Spec\n"
    readme = b"Protocol.\n"
    license_text = b"License.\n"
    (source_text / "Protocol.tla").write_bytes(root)
    (source_text / "Helper.tla").write_bytes(helper)
    (source_text / "README.md").write_bytes(readme)
    (package / "upstream/LICENSE").write_bytes(license_text)
    if configs:
        (source_text / "Protocol.cfg").write_bytes(config)

    def local(role: str, path: str, data: bytes) -> dict[str, str]:
        return {
            "role": role,
            "source_path": path,
            "local_path": f"upstream/{path}",
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    config_paths = ["spec/Protocol.cfg"] if configs else []
    local_files = [
        local("license", "LICENSE", license_text),
        local("dependency", "spec/Helper.tla", helper),
        local("document", "spec/README.md", readme),
        local("root", "spec/Protocol.tla", root),
    ]
    if configs:
        local_files.append(local("config", "spec/Protocol.cfg", config))
    manifest = {
        "schema_version": "1.0",
        "task_id": "sample",
        "prompt_version": "1.0",
        "split": "unassigned",
        "domain": "distributed",
        "category": "consensus_smr",
        "source_record": {
            "source_id": "example-protocol",
            "lineage": "sample",
            "repository": "https://github.com/example/protocol",
            "commit": "0" * 40,
            "root": "spec/Protocol.tla",
            "configs": config_paths,
            "documents": ["spec/README.md"],
            "module_search_paths": [],
            "license": {
                "identifier": "MIT",
                "url": "https://github.com/example/protocol/blob/main/LICENSE",
                "source_path": "LICENSE",
            },
        },
        "local_files": local_files,
        "prompt_path": "task-input/prompt.md",
        "curator_status": status,
        "notes": "",
    }
    if not check_deadlocks:
        manifest["source_record"]["tlc"] = {
            "check_deadlocks": False,
            "record": {
                "path": "spec/README.md",
                "line_start": 1,
                "line_end": 1,
            },
        }
    if status in {"prompt_ready", "planned", "draft", "audited", "released"}:
        sections = [
            "Model",
            "State",
            "Communication",
            "Transitions",
            "Faults",
            "Fairness",
            "Properties",
            "Observable Interface",
            "Deliverables",
        ]
        (package / "task-input/prompt.md").write_text(
            "# Natural-language task\n\n"
            + "\n\n".join(
                f"## {section}\n\nBased on the source prose for {section}."
                for section in sections
            ),
            encoding="utf-8",
        )
    path = package / "hidden-eval-data/manifest.yaml"
    path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return path


def test_smoke_runs_sany_and_all_declared_configs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = smoke_task(
        manifest, toolchain, timeout_seconds=17, workers=8
    )

    assert result["diagnostic_passed"] is True
    assert result["schema_version"] == "2.0"
    assert result["kind"] == "source_module_build_probe"
    assert result["source_validation"]["valid"] is True
    assert "official_pass" not in result
    assert "behavior_score" not in result
    assert "curator_status" not in result
    assert result["execution_attempted"] is True
    assert [call[0] for call in toolchain.calls] == ["sany", "tlc"]
    assert toolchain.calls[1][2:] == (17, 8)
    assert toolchain.coverage_calls == [True]
    assert toolchain.deadlock_check_calls == [True]
    assert result["tlc"][0]["config"] == "spec/Protocol.cfg"
    assert result["tlc"][0]["entry_module"] == "spec/Protocol.tla"
    assert result["limits"]["workers"] == 8
    assert result["limits"]["max_heap_mb"] is None
    assert result["limits"]["check_deadlocks"] is True
    assert result["checks"] == {
        "package": True,
        "sany": True,
        "original_tlc": True,
        "state_reached": True,
        "action_coverage_observed": False,
        "required_api": None,
        "required_action_reachability": None,
    }


def test_source_api_check_resolves_private_alias_maps(tmp_path: Path) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    package = manifest.parent.parent
    source = package / "upstream/spec/Protocol.tla"
    source.write_text(
        """---- MODULE Protocol ----
CONSTANT Nodes
VARIABLE state
Step(node) == state' = node
TypeOK == TRUE
====
""",
        encoding="utf-8",
    )
    payload = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    for item in payload["local_files"]:
        if item["source_path"] == "spec/Protocol.tla":
            item["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")
    (package / "task-input/interface.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "task_id": "sample",
                "interface": {
                    "constants": ["Nodes"],
                    "variables": ["V1"],
                    "actions": ["A1(node)"],
                    "operators": ["O1"],
                },
            }
        ),
        encoding="utf-8",
    )
    contract = package / "hidden-eval-data/source-adapter.yaml"
    contract.parent.mkdir(parents=True, exist_ok=True)
    contract.write_text(
        yaml.safe_dump(
            {
                "source_variables": {"state": "V1"},
                "source_actions": {"Step": "A1"},
                "source_operators": {"TypeOK": "O1"},
            }
        ),
        encoding="utf-8",
    )
    task = load_model(manifest, TaskSpec)

    result = _required_api_diagnostic(
        task, package, [(source, "spec/Protocol.tla")]
    )

    assert result["passed"] is True
    assert result["required_actions"] == ["Step"]


def test_source_api_check_resolves_public_next_and_its_alias(tmp_path: Path) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    package = manifest.parent.parent
    source = package / "upstream/spec/Protocol.tla"
    source.write_text(
        """---- MODULE Protocol ----
VARIABLE state
SourceNext == state' = state
====
""",
        encoding="utf-8",
    )
    payload = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    for item in payload["local_files"]:
        if item["source_path"] == "spec/Protocol.tla":
            item["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")
    (package / "task-input/interface.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "task_id": "sample",
                "interface": {
                    "constants": [],
                    "variables": ["V1"],
                    "actions": [],
                    "operators": ["Next", "O1"],
                },
            }
        ),
        encoding="utf-8",
    )
    contract = package / "hidden-eval-data/source-adapter.yaml"
    contract.parent.mkdir(parents=True, exist_ok=True)
    contract.write_text(
        yaml.safe_dump(
            {
                "next_operator": "Next",
                "source_next_operator_path": ["SourceNext"],
                "source_variables": {"state": "V1"},
                "source_operators": {"SourceNext": "O1"},
            }
        ),
        encoding="utf-8",
    )
    task = load_model(manifest, TaskSpec)

    result = _required_api_diagnostic(
        task, package, [(source, "spec/Protocol.tla")]
    )

    assert result["passed"] is True
    assert result["missing"]["operators"] == []


def test_smoke_runs_same_stem_config_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    package = manifest.parent.parent
    payload = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    wrapper = b"---- MODULE Test1 ----\nEXTENDS Protocol\n====\n"
    config = b"SPECIFICATION Spec\n"
    (package / "upstream/spec/Test1.tla").write_bytes(wrapper)
    (package / "upstream/spec/Test1.cfg").write_bytes(config)
    payload["source_record"]["configs"] = ["spec/Test1.cfg"]
    payload["local_files"] = [
        item
        for item in payload["local_files"]
        if item["source_path"] != "spec/Protocol.cfg"
    ]
    payload["local_files"].extend(
        [
            {
                "role": "dependency",
                "source_path": "spec/Test1.tla",
                "local_path": "upstream/spec/Test1.tla",
                "sha256": hashlib.sha256(wrapper).hexdigest(),
            },
            {
                "role": "config",
                "source_path": "spec/Test1.cfg",
                "local_path": "upstream/spec/Test1.cfg",
                "sha256": hashlib.sha256(config).hexdigest(),
            },
        ]
    )
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = smoke_task(manifest, toolchain)

    assert [call[:2] for call in toolchain.calls] == [
        ("sany", "Protocol.tla"),
        ("sany", "Test1.tla"),
        ("tlc", "Test1.cfg"),
    ]
    assert result["tlc"][0]["entry_module"] == "spec/Test1.tla"
    assert [entry["entry_module"] for entry in result["sany_entries"]] == [
        "Protocol.tla",
        "Test1.tla",
    ]


def test_failed_config_wrapper_does_not_block_other_config_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    package = manifest.parent.parent
    payload = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    bad_wrapper = b"---- MODULE Bad ----\nEXTENDS Protocol\n====\n"
    bad_config = b"SPECIFICATION Spec\n"
    (package / "upstream/spec/Bad.tla").write_bytes(bad_wrapper)
    (package / "upstream/spec/Bad.cfg").write_bytes(bad_config)
    payload["source_record"]["configs"].append("spec/Bad.cfg")
    payload["local_files"].extend(
        [
            {
                "role": "dependency",
                "source_path": "spec/Bad.tla",
                "local_path": "upstream/spec/Bad.tla",
                "sha256": hashlib.sha256(bad_wrapper).hexdigest(),
            },
            {
                "role": "config",
                "source_path": "spec/Bad.cfg",
                "local_path": "upstream/spec/Bad.cfg",
                "sha256": hashlib.sha256(bad_config).hexdigest(),
            },
        ]
    )
    manifest.write_text(yaml.safe_dump(payload), encoding="utf-8")
    toolchain = FakeToolchain(
        _make_pinned_jar(tmp_path, monkeypatch), fail_sany_modules={"Bad.tla"}
    )

    result = smoke_task(manifest, toolchain)

    assert result["diagnostic_passed"] is False
    assert result["tlc"][0]["attempted"] is True
    assert result["tlc"][1]["attempted"] is False
    assert result["tlc"][1]["reason"] == "entry_module_sany_failed"


def test_smoke_disables_deadlock_check_only_when_source_declares_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(
        tmp_path, status="prompt_ready", check_deadlocks=False
    )
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = smoke_task(manifest, toolchain)

    assert toolchain.deadlock_check_calls == [False]
    assert result["limits"]["check_deadlocks"] is False


def test_smoke_accepts_high_resource_retry_limits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = smoke_task(
        manifest, toolchain, timeout_seconds=1_800, workers=16
    )

    assert result["limits"]["tlc_timeout_seconds_per_config"] == 1_800
    assert result["limits"]["workers"] == 16
    assert toolchain.calls[1][2:] == (1_800, 16)


def test_smoke_without_config_cannot_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, configs=False)
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = smoke_task(manifest, toolchain)

    # A source without a declared finite configuration executes nothing. An
    # empty run list must not pass through `all([])`.
    assert result["execution_attempted"] is False
    assert result["tlc"] == []
    assert result["diagnostic_passed"] is False
    assert result["checks"]["sany"] is True
    assert result["checks"]["original_tlc"] is False


def test_smoke_hides_host_paths_from_the_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    toolchain = FakeToolchain(
        _make_pinned_jar(tmp_path, monkeypatch), echo_paths=True
    )

    result = smoke_task(manifest, toolchain)

    recorded = result["sany"]["stdout_tail"] + result["tlc"][0]["stdout_tail"]
    assert "<work>" in recorded
    assert tempfile.gettempdir() not in recorded
    assert str(tmp_path) not in recorded
    # The record keeps the module file names.
    assert "Protocol.tla" in recorded


def test_smoke_records_the_package_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = smoke_task(manifest, toolchain)

    assert set(result["inputs"]) == {
        "source_record_sha256",
        "interface_sha256",
        "curator_model_sha256",
    }
    assert len(result["inputs"]["source_record_sha256"]) == 64
    assert result["inputs"]["interface_sha256"] is None


def test_smoke_rejects_unpinned_jar(tmp_path: Path) -> None:
    manifest = _package(tmp_path)
    jar = tmp_path / "wrong.jar"
    jar.write_bytes(b"wrong")

    with pytest.raises(ValueError, match=TLAPLUS_TOOLS_SHA256):
        smoke_task(manifest, FakeToolchain(jar))


def test_candidate_diagnostic_never_claims_behavior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    (candidate / "Solution.tla").write_text(
        "---- MODULE Solution ----\n====\n", encoding="utf-8"
    )
    (candidate / "Solution.cfg").write_text(
        "SPECIFICATION Spec\n", encoding="utf-8"
    )
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = diagnose_task_candidate(manifest, candidate, toolchain)

    assert result["diagnostic_passed"] is True
    assert result["behavior_equivalence_assessed"] is False
    assert result["official_pass"] is None
    assert result["behavior_score"] is None
    assert result["tlc"]["config"] == "Solution.cfg"
    assert toolchain.coverage_calls == [True]
    assert toolchain.deadlock_check_calls == [True]
    assert result["limits"]["check_deadlocks"] is True
    assert result["checks"]["state_reached"] is True
    assert result["checks"]["required_api"] is None


def test_candidate_uses_source_declared_deadlock_setting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(
        tmp_path, status="prompt_ready", check_deadlocks=False
    )
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    (candidate / "Solution.tla").write_text(
        "---- MODULE Solution ----\n====\n", encoding="utf-8"
    )
    (candidate / "Solution.cfg").write_text(
        "SPECIFICATION Spec\n", encoding="utf-8"
    )
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = diagnose_task_candidate(manifest, candidate, toolchain)

    assert toolchain.deadlock_check_calls == [False]
    assert result["limits"]["check_deadlocks"] is False


def test_candidate_required_api_checks_names_and_arities(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    package = manifest.parent.parent
    (package / "task-input/interface.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "task_id": "sample",
                "interface": {
                    "constants": ["Nodes"],
                    "variables": ["state"],
                    "actions": ["Step(node)"],
                    "operators": ["Init", "Next"],
                },
            }
        ),
        encoding="utf-8",
    )
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    (candidate / "Solution.tla").write_text(
        """---- MODULE Solution ----
CONSTANT Nodes
VARIABLE state
Init == state = 0
Next == Step(CHOOSE node \\in Nodes : TRUE)
Step(node) == state' = node
====
""",
        encoding="utf-8",
    )
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = diagnose_task_candidate(manifest, candidate, toolchain)

    assert result["checks"]["required_api"] is True
    assert result["required_api"]["missing"] == {
        "constants": [],
        "variables": [],
        "actions": [],
        "operators": [],
    }
    assert result["diagnostic_passed"] is True


def test_candidate_required_api_fails_closed_on_missing_action(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    package = manifest.parent.parent
    (package / "task-input/interface.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "task_id": "sample",
                "interface": {
                    "constants": [],
                    "variables": [],
                    "actions": ["Step(node)"],
                    "operators": ["Init"],
                },
            }
        ),
        encoding="utf-8",
    )
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    (candidate / "Solution.tla").write_text(
        "---- MODULE Solution ----\nInit == TRUE\n====\n",
        encoding="utf-8",
    )
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = diagnose_task_candidate(manifest, candidate, toolchain)

    assert result["checks"]["required_api"] is False
    assert result["required_api"]["missing"]["actions"] == ["Step/1"]
    assert result["diagnostic_passed"] is False


def test_candidate_rejects_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path, status="prompt_ready")
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    target = tmp_path / "outside.tla"
    target.write_text("---- MODULE Solution ----\n====\n", encoding="utf-8")
    (candidate / "Solution.tla").symlink_to(target)
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    with pytest.raises(ValueError, match="symlinks"):
        diagnose_task_candidate(manifest, candidate, toolchain)


def test_candidate_requires_prompt_ready_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _package(tmp_path)
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    (candidate / "Solution.tla").write_text(
        "---- MODULE Solution ----\n====\n", encoding="utf-8"
    )
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    with pytest.raises(ValueError, match="prompt-ready task"):
        diagnose_task_candidate(manifest, candidate, toolchain)
