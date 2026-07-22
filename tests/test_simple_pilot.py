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
