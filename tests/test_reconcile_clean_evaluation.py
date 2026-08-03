from __future__ import annotations

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import ModuleType

from tla_agent_bench.executor import AgentKind
from tla_agent_bench.run.stages import plan_scored_evaluation


def _module() -> ModuleType:
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "reconcile-clean-evaluation"
    )
    loader = SourceFileLoader("reconcile_clean_evaluation", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module
    loader.exec_module(module)
    return module


def test_reconciliation_keeps_agent_limit_outcomes() -> None:
    module = _module()

    for reason in (
        "token_limit",
        "tool_call_limit",
        "wall_time",
        "wall_time_limit",
    ):
        assert module.generation_is_eligible(
            {"termination_reason": reason}
        )
    assert module.generation_is_eligible(
        {
            "termination_reason": "completed",
            "exit_code": 0,
            "agent_completed": True,
            "usage_verified": True,
        }
    )
    assert not module.generation_is_eligible(
        {
            "termination_reason": "agent_error",
            "exit_code": 1,
            "agent_completed": False,
            "usage_verified": False,
        }
    )


def test_reconciliation_reuses_the_exact_identity_and_pinned_image() -> None:
    module = _module()
    configuration = module.Configuration(
        "model-a", "codex", "model-a", "high"
    )
    planned = {
        "run_seed": 3,
        "task_id": "task-a",
        "run_id": "task-a-seed3",
    }

    generation = module.generation_command(configuration, planned)
    score = module.score_command(configuration, planned, rescore=True)

    for command in (generation, score):
        assert command[command.index("--seed") + 1] == "3"
        assert command[command.index("--task-id") + 1] == "task-a"
        assert (
            command[command.index("--evaluator-image") + 1]
            == module.EVALUATOR_IMAGE
        )
    assert generation[generation.index("--through") + 1] == "generate"
    assert score[score.index("--from") + 1] == "score"
    assert score[score.index("--through") + 1] == "score"
    assert "--rescore" in score


def test_reconciliation_restores_the_complete_plan(tmp_path: Path) -> None:
    module = _module()
    module.RESULTS = tmp_path
    configuration = module.Configuration(
        "model-a", "codex", "model-a", "high"
    )
    plan = plan_scored_evaluation(
        agent=AgentKind.CODEX,
        model="model-a",
        seeds=[1, 2, 3],
    )
    configuration.root.mkdir(parents=True)
    (configuration.root / "plan.json").write_text(
        '{"runs": [{"run_id": "one-retry"}]}\n',
        encoding="utf-8",
    )

    runs = module.planned_runs(configuration)

    assert len(runs) == 118  # 118 scored tasks x 1 run label
    restored = module.read_json(configuration.root / "plan.json")
    assert len(restored["runs"]) == 118
