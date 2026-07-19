#!/usr/bin/env python3
"""Generate the worker-cycle trace basis and concrete semantic mutants."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/worker-cycle"
PRIVATE = TASK / "private"
BASE = ROOT / "examples/submissions/worker-cycle/direct"
OUT = ROOT / "curation/mutants/worker-cycle"


def step(action: str, process: str) -> dict:
    return {"action": action, "arguments": [process], "post": {}}


S0, S1 = step("Start", "p0"), step("Start", "p1")
F0, F1 = step("Finish", "p0"), step("Finish", "p1")
R0, R1 = step("Reset", "p0"), step("Reset", "p1")


def witness(identifier: str, kind: str, description: str, steps: list[dict]) -> dict:
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": "small",
        "machine_validated": False,
        "audit_result_digest": None,
    }


positive = [
    witness("positive-start-p0", "positive", "p0 starts.", [S0]),
    witness("positive-start-p1", "positive", "p1 starts.", [S1]),
    witness("positive-finish-p0", "positive", "p0 starts and finishes.", [S0, F0]),
    witness("positive-finish-p1", "positive", "p1 starts and finishes.", [S1, F1]),
    witness("positive-cycle-p0", "positive", "p0 completes one cycle.", [S0, F0, R0]),
    witness("positive-cycle-p1", "positive", "p1 completes one cycle.", [S1, F1, R1]),
    witness("positive-both-start", "positive", "Both workers start.", [S0, S1]),
    witness("positive-both-p0-finishes", "positive", "Both start and p0 finishes.", [S0, S1, F0]),
    witness("positive-both-p1-finishes", "positive", "Both start and p1 finishes.", [S0, S1, F1]),
    witness("positive-finish-before-other-start", "positive", "p0 finishes before p1 starts.", [S0, F0, S1]),
    witness("positive-reset-amid-other-ready", "positive", "p0 resets while p1 waits ready.", [S0, F0, S1, R0]),
    witness("positive-both-finish-p0-first", "positive", "Both finish with p0 first.", [S0, S1, F0, F1]),
    witness("positive-both-finish-p1-first", "positive", "Both finish with p1 first.", [S0, S1, F1, F0]),
    witness("positive-restart-p0", "positive", "p0 starts a second cycle.", [S0, F0, R0, S0]),
    witness("positive-refinish-p0", "positive", "p0 finishes in a second cycle.", [S0, F0, R0, S0, F0]),
    witness("positive-two-cycles-p0", "positive", "p0 completes two cycles.", [S0, F0, R0, S0, F0, R0]),
    witness("positive-p0-resets-before-p1-finish", "positive", "p0 resets before p1 finishes.", [S0, S1, F0, R0, F1]),
    witness("positive-p1-resets-before-p0-finish", "positive", "p1 resets before p0 finishes.", [S0, S1, F1, R1, F0]),
    witness("positive-p0-cycle-then-p1", "positive", "p1 finishes after p0 cycles.", [S0, F0, R0, S1, F1]),
    witness("positive-p1-cycle-then-p0", "positive", "p0 finishes after p1 cycles.", [S1, F1, R1, S0, F0]),
]

negative = [
    witness("negative-finish-initial", "negative", "An idle worker cannot finish.", [F0]),
    witness("negative-reset-initial", "negative", "An idle worker cannot reset.", [R0]),
    witness("negative-start-twice", "negative", "A ready worker cannot start again.", [S0, S0]),
    witness("negative-reset-ready", "negative", "A ready worker cannot reset.", [S0, R0]),
    witness("negative-finish-twice", "negative", "A done worker cannot finish again.", [S0, F0, F0]),
    witness("negative-start-done", "negative", "A done worker cannot start.", [S0, F0, S0]),
    witness("negative-reset-twice", "negative", "An idle worker cannot reset twice.", [S0, F0, R0, R0]),
    witness("negative-finish-after-reset", "negative", "An idle worker cannot finish.", [S0, F0, R0, F0]),
    witness("negative-start-done-amid-ready", "negative", "Done p0 cannot start while p1 is ready.", [S0, S1, F0, S0]),
    witness("negative-refinish-amid-ready", "negative", "Done p0 cannot finish again.", [S0, S1, F0, F0]),
    witness("negative-reset-other-ready", "negative", "Ready p0 cannot reset after p1 finishes.", [S0, S1, F1, R0]),
    witness("negative-reset-ready-p1", "negative", "Ready p1 cannot reset.", [S0, F0, S1, R1]),
    witness("negative-reset-second-ready", "negative", "Restarted p0 cannot reset.", [S0, F0, R0, S0, R0]),
    witness("negative-restart-twice", "negative", "Restarted p0 cannot start twice.", [S0, F0, R0, S0, S0]),
    witness("negative-refinish-second-cycle", "negative", "Done p0 cannot finish twice in cycle two.", [S0, F0, R0, S0, F0, F0]),
    witness("negative-double-reset-amid-done", "negative", "p0 cannot reset twice while p1 is done.", [S0, S1, F0, R0, R0]),
    witness("negative-double-reset-p1", "negative", "p1 cannot reset twice.", [S0, S1, F1, R1, R1]),
    witness("negative-finish-idle-other", "negative", "Idle p1 cannot finish after p0 cycles.", [S0, F0, R0, F1]),
    witness("negative-reset-idle-other", "negative", "Idle p0 cannot reset after p1 cycles.", [S1, F1, R1, R0]),
    witness("negative-refinish-p1-after-reset", "negative", "Reset p1 cannot finish without restarting.", [S1, S0, F1, R1, F1]),
]

PRIVATE.joinpath("traces.yaml").write_text(
    yaml.safe_dump(
        {"schema_version": "1.0", "task_id": "worker-cycle", "witnesses": positive + negative},
        sort_keys=False,
    ),
    encoding="utf-8",
)


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError((old, text.count(old)))
    return text.replace(old, new, 1)


source = BASE.joinpath("Solution.tla").read_text(encoding="utf-8")
transforms = [
    ("start-no-idle", "dropped_guard", "Allow a non-idle worker to start.", "negative-start-twice",
     lambda x: replace_once(x, 'Start(p) == phase[p] = "idle" /\\', "Start(p) == TRUE /\\ ")),
    ("start-skips-ready", "split_atomic_action", "Start moves directly to done.", "positive-finish-p0",
     lambda x: replace_once(x, 'Start(p) == phase[p] = "idle" /\\ phase\' = [phase EXCEPT ![p] = "ready"]',
                            'Start(p) == phase[p] = "idle" /\\ phase\' = [phase EXCEPT ![p] = "done"]')),
    ("finish-no-ready", "dropped_guard", "Allow a non-ready worker to finish.", "negative-finish-initial",
     lambda x: replace_once(x, 'Finish(p) == phase[p] = "ready" /\\', "Finish(p) == TRUE /\\ ")),
    ("finish-skips-done", "split_atomic_action", "Finish moves directly to idle.", "positive-cycle-p0",
     lambda x: replace_once(x, 'Finish(p) == phase[p] = "ready" /\\ phase\' = [phase EXCEPT ![p] = "done"]',
                            'Finish(p) == phase[p] = "ready" /\\ phase\' = [phase EXCEPT ![p] = "idle"]')),
    ("reset-no-done", "dropped_guard", "Allow a non-done worker to reset.", "negative-reset-initial",
     lambda x: replace_once(x, 'Reset(p) == phase[p] = "done" /\\', "Reset(p) == TRUE /\\ ")),
    ("reset-to-ready", "split_atomic_action", "Reset moves to ready rather than idle.", "positive-restart-p0",
     lambda x: replace_once(x, 'Reset(p) == phase[p] = "done" /\\ phase\' = [phase EXCEPT ![p] = "idle"]',
                            'Reset(p) == phase[p] = "done" /\\ phase\' = [phase EXCEPT ![p] = "ready"]')),
    ("start-disabled", "dropped_guard", "Disable Start.", "positive-start-p0",
     lambda x: replace_once(x, 'Start(p) == phase[p] = "idle" /\\', 'Start(p) == FALSE /\\ phase[p] = "idle" /\\')),
    ("finish-disabled", "dropped_guard", "Disable Finish.", "positive-finish-p0",
     lambda x: replace_once(x, 'Finish(p) == phase[p] = "ready" /\\', 'Finish(p) == FALSE /\\ phase[p] = "ready" /\\')),
    ("reset-disabled", "dropped_guard", "Disable Reset.", "positive-cycle-p0",
     lambda x: replace_once(x, 'Reset(p) == phase[p] = "done" /\\', 'Reset(p) == FALSE /\\ phase[p] = "done" /\\')),
    ("reset-stays-done", "missing_acknowledgement", "Reset leaves the worker done.", "positive-restart-p0",
     lambda x: replace_once(x, 'Reset(p) == phase[p] = "done" /\\ phase\' = [phase EXCEPT ![p] = "idle"]',
                            'Reset(p) == phase[p] = "done" /\\ phase\' = phase')),
    ("nondeterministic-init", "dropped_guard", "Allow any well-typed initial phase.", "negative-finish-initial",
     lambda x: replace_once(x, 'Init == phase = [p \\in Proc |-> "idle"]',
                            'Init == phase \\in [Proc -> {"idle", "ready", "done"}]')),
    ("coupled-start", "split_atomic_action", "Starting one worker also makes every worker ready.", "positive-both-start",
     lambda x: replace_once(x, 'phase\' = [phase EXCEPT ![p] = "ready"]',
                            'phase\' = [q \\in Proc |-> "ready"]')),
    ("omit-fairness", "weakened_fairness", "Remove all action fairness.", "candidate-ready-progress",
     lambda x: replace_once(x, 'Spec == Init /\\ [][Next]_vars /\\ Fairness',
                            'Spec == Init /\\ [][Next]_vars')),
    ("omit-finish-fairness", "weakened_fairness", "Remove weak fairness for Finish.", "omitted-finish-fairness",
     lambda x: replace_once(x, 'WF_vars(Finish(p))', 'TRUE')),
]

OUT.mkdir(parents=True, exist_ok=True)
records = []
cfg = BASE.joinpath("Solution.cfg").read_text(encoding="utf-8")
manifest = BASE.joinpath("submission.json").read_text(encoding="utf-8")
for mutant_id, kind, description, distinguishing_witness, transform in transforms:
    directory = OUT / mutant_id
    directory.mkdir(parents=True, exist_ok=True)
    directory.joinpath("Solution.tla").write_text(transform(source), encoding="utf-8")
    directory.joinpath("Solution.cfg").write_text(cfg, encoding="utf-8")
    directory.joinpath("submission.json").write_text(manifest, encoding="utf-8")
    records.append(
        {
            "mutant_id": mutant_id,
            "kind": kind,
            "description": description,
            "changed_assumption": description,
            "distinguishing_witness": distinguishing_witness,
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        }
    )

for counterfactual, operator in (("safety-false", "Safety"), ("liveness-false", "Liveness")):
    directory = OUT / counterfactual
    directory.mkdir(parents=True, exist_ok=True)
    changed = replace_once(source, f"{operator} ==", f"{operator} == FALSE /\\")
    directory.joinpath("Solution.tla").write_text(changed, encoding="utf-8")
    directory.joinpath("Solution.cfg").write_text(cfg, encoding="utf-8")
    directory.joinpath("submission.json").write_text(manifest, encoding="utf-8")

PRIVATE.joinpath("mutants.yaml").write_text(
    yaml.safe_dump(
        {"schema_version": "1.0", "task_id": "worker-cycle", "mutants": records},
        sort_keys=False,
    ),
    encoding="utf-8",
)
OUT.joinpath("generation.json").write_text(
    json.dumps({"positive": 20, "negative": 20, "mutants": 14}, indent=2) + "\n",
    encoding="utf-8",
)
