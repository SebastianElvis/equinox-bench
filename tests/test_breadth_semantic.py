from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.breadth_semantic import (
    ObservableSemanticContract,
    _classify_tlc,
    evaluate_breadth_semantics,
    extract_constant_config,
    render_refinement_wrapper,
    render_semantic_config,
)
from tla_agent_bench.cli import _parser
from tla_agent_bench.models import ProcessResult


def _contract() -> ObservableSemanticContract:
    return ObservableSemanticContract(
        oracle_module="Protocol",
        constants=["Node"],
        variables=["messages", "state"],
        oracle_state_constraint="Bounded",
    )


def test_extract_constant_config_drops_oracle_verdict_directives() -> None:
    original = """\
CONSTANTS
  Node = {n1, n2}
  Nil = Nil
Init <- ModelInit

SPECIFICATION OracleSpec
INVARIANT OracleSafety
CONSTRAINT Bounded
"""

    extracted = extract_constant_config(original)
    rendered = render_semantic_config(original, state_constraint="Bounded")

    assert "Node = {n1, n2}" in extracted
    assert "Init <- ModelInit" in extracted
    assert "SPECIFICATION OracleSpec" not in extracted
    assert "OracleSafety" not in rendered
    assert "SPECIFICATION Spec" in rendered
    assert "INVARIANT SemanticAgreement" in rendered
    assert "CONSTRAINT SemanticStateConstraint" in rendered


def test_wrapper_checks_initial_and_step_inclusion_without_text_similarity() -> None:
    wrapper = render_refinement_wrapper(
        module_name="SemanticOracleToCandidate",
        source_module="Protocol",
        target_module="Solution",
        contract=_contract(),
        source_state_constraint="Bounded",
    )

    assert "Source == INSTANCE Protocol" in wrapper
    assert "Target == INSTANCE Solution" in wrapper
    assert "semanticViolation = ~Target!Init" in wrapper
    assert "semanticViolation' = (semanticViolation \\/ ~" in wrapper
    assert "Source!Next \\/ UNCHANGED observableVars" in wrapper
    assert "Target!Next \\/ UNCHANGED observableVars" in wrapper
    assert "SemanticAgreement == ~semanticViolation" in wrapper
    assert "SemanticStateConstraint == Source!Bounded" in wrapper
    assert "Node <- Node" in wrapper
    assert "messages <- messages" in wrapper


def test_wrapper_can_use_a_shared_evaluator_scope_module() -> None:
    contract = ObservableSemanticContract(
        oracle_module="Protocol",
        constants=["Node"],
        variables=["state"],
        shared_scope_module="FiniteScope",
        shared_scope_state_constraint="StateConstraint",
    )

    wrapper = render_refinement_wrapper(
        module_name="SemanticOracleToCandidate",
        source_module="Protocol",
        target_module="Solution",
        contract=contract,
    )

    assert "INSTANCE FiniteScope" in wrapper
    assert "Node <- Node" in wrapper
    assert "state <- state" in wrapper
    assert "SemanticStateConstraint == StateConstraint" in wrapper
    assert "Source!StateConstraint" not in wrapper


def test_tlc_result_classification_is_honest() -> None:
    ok = ProcessResult(command=[], exit_code=0, duration_seconds=0.1)
    mismatch = ProcessResult(
        command=[],
        exit_code=12,
        duration_seconds=0.1,
        stdout="Error: Invariant SemanticAgreement is violated.",
    )
    parse_error = ProcessResult(
        command=[],
        exit_code=1,
        duration_seconds=0.1,
        stderr="Semantic errors:",
    )
    timeout = ProcessResult(
        command=[],
        exit_code=None,
        duration_seconds=1.0,
        timed_out=True,
    )

    assert _classify_tlc(ok) == "pass"
    assert _classify_tlc(mismatch) == "semantic_mismatch"
    assert _classify_tlc(parse_error) == "infrastructure_error"
    assert _classify_tlc(timeout) == "timeout"


def test_contract_rejects_duplicate_or_overlapping_state_names() -> None:
    try:
        ObservableSemanticContract(
            oracle_module="Protocol",
            constants=["Node"],
            variables=["Node"],
        )
    except ValueError as exc:
        assert "disjoint" in str(exc)
    else:
        raise AssertionError("overlapping constant and variable must be rejected")


def test_contract_requires_both_shared_scope_fields() -> None:
    with pytest.raises(ValueError, match="must be declared together"):
        ObservableSemanticContract(
            oracle_module="Protocol",
            variables=["state"],
            shared_scope_module="FiniteScope",
        )


class _FakeToolchain:
    def __init__(self, jar: Path) -> None:
        self.jar = jar
        self.wrappers: list[str] = []

    def sany(self, module: str, cwd: Path, timeout: int = 60) -> ProcessResult:
        self.wrappers.append((cwd / module).read_text(encoding="utf-8"))
        return ProcessResult(
            command=["sany", module], exit_code=0, duration_seconds=0.01
        )

    def tlc(
        self,
        module: str,
        cwd: Path,
        config: str | None,
        timeout: int,
        workers: int = 1,
        **_: object,
    ) -> ProcessResult:
        assert config is not None
        assert "INVARIANT SemanticAgreement" in (cwd / config).read_text(
            encoding="utf-8"
        )
        return ProcessResult(
            command=["tlc", module],
            exit_code=0,
            duration_seconds=0.02,
            states_found=4,
            distinct_states=3,
        )


def _semantic_package(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    package = tmp_path / "task"
    imported = package / "upstream/spec"
    imported.mkdir(parents=True)
    oracle = b"""---- MODULE Protocol ----
CONSTANT Node
VARIABLE state
Init == state = 0
Next == state' = 1 - state
====
"""
    config = b"CONSTANT Node = n1\nSPECIFICATION OracleSpec\n"
    readme = b"Protocol description.\n"
    license_text = b"MIT\n"
    (imported / "Protocol.tla").write_bytes(oracle)
    (imported / "Protocol.cfg").write_bytes(config)
    (imported / "README.md").write_bytes(readme)
    (package / "upstream/LICENSE").write_bytes(license_text)

    def local(role: str, path: str, data: bytes) -> dict[str, str]:
        return {
            "role": role,
            "upstream_path": path,
            "local_path": f"upstream/{path}",
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    manifest = {
        "schema_version": "1.0",
        "task_id": "semantic-sample",
        "domain": "distributed",
        "category": "consensus_smr",
        "source": {
            "repository": "https://github.com/example/protocol",
            "commit": "0" * 40,
            "root": "spec/Protocol.tla",
            "configs": ["spec/Protocol.cfg"],
            "documents": ["spec/README.md"],
            "module_search_paths": [],
            "license": {
                "identifier": "MIT",
                "url": "https://github.com/example/protocol/blob/main/LICENSE",
                "upstream_path": "LICENSE",
            },
        },
        "local_files": [
            local("license", "LICENSE", license_text),
            local("root", "spec/Protocol.tla", oracle),
            local("config", "spec/Protocol.cfg", config),
            local("document", "spec/README.md", readme),
        ],
        "prompt_path": "prompt.md",
        "status": "prompt_ready",
        "notes": "",
    }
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
        "Provenance",
    ]
    (package / "prompt.md").write_text(
        "# Task\n\n"
        + "\n\n".join(
            f"## {section}\n\nSource-grounded prose for {section}."
            for section in sections
        ),
        encoding="utf-8",
    )
    manifest_path = package / "breadth-task.yaml"
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    contract_path = package / "observable-contract.yaml"
    contract_path.write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "oracle_module": "Protocol",
                "constants": ["Node"],
                "variables": ["state"],
            }
        ),
        encoding="utf-8",
    )
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    (candidate / "Solution.tla").write_text(
        """---- MODULE Solution ----
CONSTANT Node
VARIABLE state
Init == state = 0
Next == state' = 1 - state
====
""",
        encoding="utf-8",
    )
    return manifest_path, candidate, contract_path, imported / "Protocol.cfg"


def test_end_to_end_semantic_pass_is_not_an_official_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, candidate, contract, config = _semantic_package(tmp_path)
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"semantic test jar")
    monkeypatch.setattr(
        "tla_agent_bench.breadth_eval.TLAPLUS_TOOLS_SHA256",
        hashlib.sha256(b"semantic test jar").hexdigest(),
    )
    toolchain = _FakeToolchain(jar)

    result = evaluate_breadth_semantics(
        manifest, candidate, contract, config, toolchain, timeout_seconds=11
    )

    assert result["semantic_equivalence_assessed"] is True
    assert result["semantic_pass"] is True
    assert result["official_pass"] is None
    assert len(toolchain.wrappers) == 2
    assert "Source == INSTANCE Protocol" in toolchain.wrappers[0]
    assert "Source == INSTANCE Solution" in toolchain.wrappers[1]


def test_cli_exposes_bounded_semantic_evaluator() -> None:
    args = _parser().parse_args(
        [
            "evaluate-breadth-semantics",
            "task/breadth-task.yaml",
            "candidate",
            "task/semantic-contract.yaml",
            "task/upstream/Protocol.cfg",
            "--timeout-seconds",
            "45",
        ]
    )

    assert args.command == "evaluate-breadth-semantics"
    assert args.timeout_seconds == 45
