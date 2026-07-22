import hashlib
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_simple_pilot_is_exact_hash_rank_sample() -> None:
    pilot = yaml.safe_load(
        (ROOT / "registry/simple-pilot-v1.yaml").read_text(encoding="utf-8")
    )
    slate = yaml.safe_load(
        (ROOT / pilot["source_slate"]).read_text(encoding="utf-8")
    )
    seed = pilot["selection"]["seed"]
    ranked = sorted(
        (
            hashlib.sha256(f"{seed}|{task['task_id']}".encode()).hexdigest(),
            task["task_id"],
        )
        for task in slate["tasks"]
    )
    expected = ranked[: pilot["selection"]["sample_size"]]
    observed = [
        (task["rank_sha256"], task["task_id"]) for task in pilot["tasks"]
    ]

    assert observed == expected
    assert len({task_id for _, task_id in observed}) == 5
    assert pilot["decision_rule"]["failures_required_per_agent"] == 4
    assert pilot["accepted_override"]["maximum_passes_per_agent"] == 2
    assert pilot["substitute_agent"] == {
        "authorized_after_fable_capacity_failure": True,
        "agent": "claude",
        "requested_model_alias": "sonnet",
        "resolved_model": "claude-sonnet-5",
        "acceptance_boundary": "at_or_below_40_percent",
        "note": pilot["substitute_agent"]["note"],
    }


def test_recorded_codex_result_matches_frozen_sample() -> None:
    pilot = yaml.safe_load(
        (ROOT / "registry/simple-pilot-v1.yaml").read_text(encoding="utf-8")
    )
    result = yaml.safe_load(
        (ROOT / "registry/simple-pilot-v1-codex-result.yaml").read_text(
            encoding="utf-8"
        )
    )

    assert result["pilot_id"] == pilot["pilot_id"]
    assert {task["task_id"] for task in result["tasks"]} == {
        task["task_id"] for task in pilot["tasks"]
    }
    assert result["summary"] == {
        "tasks": 5,
        "passes": 2,
        "failures": 3,
        "excluded": 0,
        "pass_rate": 0.4,
        "below_40_percent": False,
        "at_or_below_40_percent": True,
        "pilot_decision_rule_met": False,
        "accepted_by_owner_override": True,
    }


def test_simple_pilot_v2_uses_the_next_five_hash_ranks() -> None:
    pilot = yaml.safe_load(
        (ROOT / "registry/simple-pilot-v2.yaml").read_text(encoding="utf-8")
    )
    slate = yaml.safe_load(
        (ROOT / pilot["source_slate"]).read_text(encoding="utf-8")
    )
    seed = pilot["selection"]["seed"]
    ranked = sorted(
        (
            hashlib.sha256(f"{seed}|{task['task_id']}".encode()).hexdigest(),
            task["task_id"],
        )
        for task in slate["tasks"]
    )
    observed = [
        (task["rank_sha256"], task["task_id"])
        for task in pilot["extension_tasks"]
    ]

    assert observed == ranked[5:10]
    assert pilot["selection"]["sample_size"] == 10
    assert pilot["decision_rule"]["maximum_passes_for_below_40_percent"] == 3
