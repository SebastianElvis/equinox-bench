from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.evaluator.contracts import (
    lint_observable_contract,
    lint_task_contract,
)
from tla_agent_bench.evaluator.validation import ValidationFailure
from tla_agent_bench.models import TaskSpec


ROOT = Path(__file__).resolve().parents[1]


def _task_payload() -> dict:
    return yaml.safe_load((ROOT / "dataset/tasks/chang-roberts-election/hidden-eval-data/manifest.yaml").read_text())


def test_exact_observable_contract_passes() -> None:
    task = TaskSpec.model_validate(_task_payload())
    result = lint_observable_contract(task)
    assert result["valid"], result["issues"]


def test_undefined_alias_and_unquoted_enum_fail() -> None:
    payload = deepcopy(_task_payload())
    payload["observable"]["variables"][0]["tla_type"] = "[Node -> Phase]"
    payload["observable"]["variables"][1]["tla_type"] = "[Node -> {idle, ready}]"
    result = lint_observable_contract(TaskSpec.model_validate(payload))
    assert not result["valid"]
    messages = " ".join(issue["message"] for issue in result["issues"])
    assert "Phase" in messages
    assert "idle" in messages
    assert "ready" in messages


def test_explicit_public_alias_passes() -> None:
    payload = deepcopy(_task_payload())
    payload["observable"]["type_definitions"] = {
        "Phase": '{"idle", "ready"}',
        "Envelope": "[sender : 1..N, phase : Phase]",
    }
    payload["observable"]["variables"][0]["tla_type"] = "[1..N -> Phase]"
    payload["observable"]["variables"][1]["tla_type"] = "SUBSET Envelope"
    task = TaskSpec.model_validate(payload)
    result = lint_observable_contract(task)
    assert result["valid"], result["issues"]


def test_required_public_operator_may_define_a_type_domain() -> None:
    payload = deepcopy(_task_payload())
    payload["observable"]["required_operators"].append("PublicId")
    payload["observable"]["variables"][0]["tla_type"] = (
        "SUBSET {PublicId[i] : i \\in 1..N}"
    )
    result = lint_observable_contract(TaskSpec.model_validate(payload))
    assert result["valid"], result["issues"]


def test_informal_record_description_fails() -> None:
    payload = deepcopy(_task_payload())
    payload["observable"]["variables"][0]["tla_type"] = "set of sender/value records"
    result = lint_observable_contract(TaskSpec.model_validate(payload))
    codes = {issue["code"] for issue in result["issues"]}
    assert "informal-type-syntax" in codes
    assert "undefined-type-name" in codes


def test_a_task_without_an_observable_block_fails_closed() -> None:
    payload = deepcopy(_task_payload())
    payload["curator_status"] = "prompt_ready"
    payload["has_liveness"] = False
    payload.pop("observable")
    with pytest.raises(ValidationFailure, match="observable interface"):
        lint_observable_contract(TaskSpec.model_validate(payload))


def test_an_intake_stage_task_package_fails_closed() -> None:
    # This package commits an task-input/interface.yaml, which names the public
    # identifiers but declares no TLA+ type. The lint reports the missing
    # input rather than an AttributeError.
    with pytest.raises(ValidationFailure, match="observable interface"):
        lint_task_contract(ROOT / "dataset/tasks/abstract-thread-barrier")


def test_cyclic_public_aliases_fail() -> None:
    payload = deepcopy(_task_payload())
    payload["observable"]["type_definitions"] = {
        "Left": "Right",
        "Right": "Left",
    }
    result = lint_observable_contract(TaskSpec.model_validate(payload))
    assert any(issue["code"] == "cyclic-type-alias" for issue in result["issues"])
