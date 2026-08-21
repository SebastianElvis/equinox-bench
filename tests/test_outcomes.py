from __future__ import annotations

from data_analysis.outcomes import five_check_pass


def test_five_checks_override_archived_token_fields() -> None:
    record = {
        "official_pass": False,
        "budget_compliant": False,
        "checks": {
            "package_build": "pass",
            "execution": "pass",
            "multiple_state": "pass",
            "required_behavior": "pass",
            "extra_behavior": "pass",
        },
    }

    assert five_check_pass(record) is True


def test_one_failed_check_rejects_a_run() -> None:
    record = {
        "official_pass": True,
        "checks": {
            "package_build": "pass",
            "execution": "pass",
            "multiple_state": "pass",
            "required_behavior": "pass",
            "extra_behavior": "behavior_mismatch",
        },
    }

    assert five_check_pass(record) is False
