from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from tla_agent_bench.intake import validate_intake_task
from tla_agent_bench.task_package import TASK_MANIFEST
from tla_agent_bench.tla.modules import stage1_input_digests


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "dataset/equinox-prompt-audit.yaml"
DELIVERABLE = "Write an executable module named `Solution` in direct TLA+.\n"


def test_fixed_task_set_has_current_satisfied_prompt_audits() -> None:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    task_ids = json.loads((ROOT / audit["task_set"]).read_text(encoding="utf-8"))

    assert audit["scope"] == "prompt_to_pinned_tla_reference"
    assert len(task_ids) == len(set(task_ids)) == 115
    assert len(audit["satisfied"]) == 115
    assert set(audit["satisfied"]) == set(task_ids)
    for task_id, (source_digest, prompt_digest) in audit["satisfied"].items():
        package = ROOT / "dataset/tasks" / task_id
        task, _ = validate_intake_task(package / TASK_MANIFEST, package_root=package)
        prompt = (package / task.prompt_path).read_bytes()

        assert source_digest == stage1_input_digests(task, package)[
            "source_record_sha256"
        ]
        assert prompt_digest == hashlib.sha256(prompt).hexdigest()
        assert prompt.decode().split("## Deliverables\n\n", 1)[1] == DELIVERABLE
