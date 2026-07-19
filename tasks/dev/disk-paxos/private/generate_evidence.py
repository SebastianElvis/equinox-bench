#!/usr/bin/env python3
"""Generate deterministic Disk Paxos witnesses, goldens, and semantic mutants."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/dev/disk-paxos"
PRIVATE = TASK / "private"
ORACLE = TASK / "oracle/Solution.tla"
GOLDEN = ROOT / "examples/submissions/disk-paxos/golden"
MUTANTS = ROOT / "curation/mutants/disk-paxos"


def s(action: str, *args: str, **post: str) -> dict:
    return {"action": action, "arguments": list(args), "post": post}


def w(identifier: str, kind: str, description: str, steps: list[dict],
      config: str = "edge") -> dict:
    return {
        "witness_id": identifier,
        "kind": kind,
        "description": description,
        "steps": steps,
        "config": config,
        "machine_validated": False,
        "audit_result_digest": None,
    }


R0 = s("RecoveryRead", "p0", "d0")
R1 = s("RecoveryRead", "p1", "d0")
F0 = s("FinishRecovery", "p0", "1")
F1 = s("FinishRecovery", "p1", "2")
W0 = s("WriteBlock", "p0", "d0")
W1 = s("WriteBlock", "p1", "d0")
Q01 = s("ReadBlock", "p0", "d0", "p1")
Q10 = s("ReadBlock", "p1", "d0", "p0")
E10 = s("FinishPhase1", "p0")
E11 = s("FinishPhase1", "p1")
E20 = s("FinishPhase2", "p0")
E21 = s("FinishPhase2", "p1")

p0_phase1 = [R0, F0, W0, Q01]
p0_phase2 = [*p0_phase1, E10, W0, Q01]
p0_done = [*p0_phase2, E20]
p1_phase1 = [R1, F1, W1, Q10]
p1_phase2 = [*p1_phase1, E11, W1, Q10]
p1_done = [*p1_phase2, E21]

positive = [
    w("positive-recovery-read-p0", "positive", "p0 reads its own persistent block.", [R0]),
    w("positive-recovery-read-p1", "positive", "p1 reads its own persistent block.", [R1]),
    w("positive-finish-recovery-p0", "positive", "p0 enters its first owned ballot.", [R0, F0]),
    w("positive-finish-recovery-p1", "positive", "p1 enters its first owned ballot.", [R1, F1]),
    w("positive-phase1-write-p0", "positive", "p0 writes its local block before reading.", [R0, F0, W0]),
    w("positive-phase1-read-p0", "positive", "p0 reads the other owner after its write.", p0_phase1),
    w("positive-phase1-write-p1", "positive", "p1 writes its local block before reading.", [R1, F1, W1]),
    w("positive-phase1-read-p1", "positive", "p1 reads the other owner after its write.", p1_phase1),
    w("positive-adopt-input-p0", "positive", "With no prior acceptance p0 adopts its input.", [*p0_phase1, E10]),
    w("positive-adopt-input-p1", "positive", "With no prior acceptance p1 adopts its input.", [*p1_phase1, E11]),
    w("positive-phase2-write-p0", "positive", "p0 persists its adopted block in phase two.", [*p0_phase1, E10, W0]),
    w("positive-phase2-read-p0", "positive", "p0 completes a phase-two disk.", p0_phase2),
    w("positive-phase2-write-p1", "positive", "p1 persists its adopted block in phase two.", [*p1_phase1, E11, W1]),
    w("positive-phase2-read-p1", "positive", "p1 completes a phase-two disk.", p1_phase2),
    w("positive-output-p0", "positive", "p0 outputs after a completed phase-two quorum.", p0_done),
    w("positive-output-p1", "positive", "p1 outputs after a completed phase-two quorum.", p1_done),
    w("positive-fail-recovery", "positive", "A failed processor restarts in recovery.",
      [s("Fail", "p0", "v0"), s("Recover", "p0")]),
    w("positive-access-loss", "positive", "Disk access may be lost and restored.",
      [s("LoseAccess", "p0", "d0"), s("RestoreAccess", "p0", "d0")]),
    w("positive-output-then-fail", "positive", "Failure erases a current output but not its history.",
      [*p0_done, s("Fail", "p0", "v0")]),
    w("positive-two-recovery-reads", "positive", "Processors may recover concurrently.", [R0, R1]),
    w("positive-three-disk-recovery", "positive", "A majority of own blocks supports recovery.",
      [s("RecoveryRead", "p0", "d0"), s("RecoveryRead", "p0", "d1"),
       s("FinishRecovery", "p0", "1")], "small"),
    w("positive-three-disk-phase1", "positive", "One same majority completes phase one.",
      [s("RecoveryRead", "p0", "d0"), s("RecoveryRead", "p0", "d1"),
       s("FinishRecovery", "p0", "1"),
       s("WriteBlock", "p0", "d0"), s("ReadBlock", "p0", "d0", "p1"),
       s("WriteBlock", "p0", "d1"), s("ReadBlock", "p0", "d1", "p1"),
       s("FinishPhase1", "p0")], "small"),
    w("positive-conflict-restart", "positive", "A higher competing block forces a fresh owned ballot.",
      [s("RecoveryRead", "p0", "d0"), s("FinishRecovery", "p0", "1"),
       s("WriteBlock", "p0", "d0"), s("RecoveryRead", "p1", "d0"),
       s("FinishRecovery", "p1", "2"), s("WriteBlock", "p1", "d0"),
       s("RestartAfterConflict", "p0", "d0", "p1", "3")], "medium"),
]

negative = [
    w("negative-finish-recovery-empty", "negative", "Recovery requires a disk quorum.", [F0]),
    w("negative-wrong-ballot-owner-p0", "negative", "p0 cannot use an even ballot.", [R0, s("FinishRecovery", "p0", "2")]),
    w("negative-wrong-ballot-owner-p1", "negative", "p1 cannot use an odd ballot.", [R1, s("FinishRecovery", "p1", "1")]),
    w("negative-write-in-recovery", "negative", "Ballot writes are disabled during recovery.", [W0]),
    w("negative-read-before-write", "negative", "A read requires a preceding same-disk write.", [R0, F0, Q01]),
    w("negative-read-own-block", "negative", "The phase read action reads another owner's block.",
      [R0, F0, W0, s("ReadBlock", "p0", "d0", "p0")]),
    w("negative-repeat-write", "negative", "A disk is written once per phase.", [R0, F0, W0, W0]),
    w("negative-repeat-read", "negative", "An owner block is recorded once per phase.", [*p0_phase1, Q01]),
    w("negative-finish-phase1-early", "negative", "Phase one needs a completed same-disk quorum.", [R0, F0, E10]),
    w("negative-finish-phase2-early", "negative", "Phase two needs a completed same-disk quorum.",
      [*p0_phase1, E10, E20]),
    w("negative-phase2-read-before-write", "negative", "Phase-two reads also follow a fresh write.",
      [*p0_phase1, E10, Q01]),
    w("negative-second-finish", "negative", "A completed processor cannot output twice.", [*p0_done, E20]),
    w("negative-recover-online", "negative", "Only a crashed processor can recover.", [s("Recover", "p0")]),
    w("negative-double-fail", "negative", "An offline processor cannot fail again.",
      [s("Fail", "p0", "v0"), s("Fail", "p0", "v0")]),
    w("negative-read-inaccessible", "negative", "An inaccessible disk cannot be read.",
      [R0, F0, s("LoseAccess", "p0", "d0"), W0]),
    w("negative-restore-access-present", "negative", "Present access cannot be restored again.",
      [s("RestoreAccess", "p0", "d0")]),
    w("negative-start-ballot-in-recovery", "negative", "Voluntary restart is not recovery.",
      [s("StartBallot", "p0", "1")]),
    w("negative-restart-same-ballot", "negative", "A voluntary restart strictly raises the ballot.",
      [R0, F0, s("StartBallot", "p0", "1")]),
    w("negative-conflict-without-write", "negative", "Conflict detection follows the local write.",
      [R0, F0, s("RestartAfterConflict", "p0", "d0", "p1", "3")]),
    w("negative-finish-majority-one-disk", "negative", "One of three disks is not a majority.",
      [s("RecoveryRead", "p0", "d0"), s("FinishRecovery", "p0", "1")], "small"),
    w("negative-split-majority-phase1", "negative", "Writing a majority without reading it is insufficient.",
      [s("RecoveryRead", "p0", "d0"), s("RecoveryRead", "p0", "d1"),
       s("FinishRecovery", "p0", "1"), s("WriteBlock", "p0", "d0"),
       s("WriteBlock", "p0", "d1"), s("ReadBlock", "p0", "d0", "p1"),
       s("FinishPhase1", "p0")], "small"),
    w("negative-out-of-scope-ballot", "negative", "Ballots remain in the finite scope.",
      [R0, s("FinishRecovery", "p0", "3")]),
    w("negative-failure-retains-output", "negative", "Failure must erase the current volatile output.",
      [*p0_done, s("Fail", "p0", "v0", decision="decision")]),
    w("negative-failure-erases-persistence", "negative", "Failure must not erase persistent disk blocks.",
      [*p0_phase1, E10, W0,
       s("Fail", "p0", "v0",
         acceptedBallot="[acceptedBallot EXCEPT ![d0][p0] = 0]")]),
]

SMALL = (TASK / "public/small.cfg").read_text().split("SPECIFICATION", 1)[0]
EDGE = (TASK / "public/edge.cfg").read_text().split("SPECIFICATION", 1)[0]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"expected exactly one occurrence of {old!r}")
    return text.replace(old, new, 1)


def make_goldens() -> None:
    GOLDEN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, GOLDEN / "Solution.tla")
    shutil.copy2(TASK / "public/edge.cfg", GOLDEN / "Solution.cfg")
    write(GOLDEN / "submission.json", json.dumps({
        "schema_version": "1.0", "entry_module": "Solution", "mode": "tla",
        "configurations": ["Solution.cfg"], "auxiliary_files": [],
    }, indent=2) + "\n")
    private_oracle = PRIVATE / "oracle"
    private_oracle.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ORACLE, private_oracle / "Solution.tla")


def config(constants: str, spec: str = "Spec",
           invariants: tuple[str, ...] = ("HiddenSafety",),
           properties: tuple[str, ...] = ()) -> str:
    lines = [constants.rstrip(), "", f"SPECIFICATION {spec}",
             "CONSTRAINT StateConstraint", "CHECK_DEADLOCK FALSE"]
    lines += [f"INVARIANT {name}" for name in invariants]
    lines += [f"PROPERTY {name}" for name in properties]
    return "\n".join(lines) + "\n"


def make_configs() -> None:
    medium = (TASK / "public/medium.cfg").read_text().split("SPECIFICATION", 1)[0]
    recovery = """CONSTANT
  Proc = {p0, p1}
  Disk = {d0, d1, d2}
  Value = {v0}
  MaxBallot = 3
  FirstProc = p0
  SecondProc = p1
  Quorum = {{d0, d1}, {d0, d2}, {d1, d2}}
  MaxOps = 2
  None = None
"""
    invalid_union = """CONSTANT
  Proc = {p0, p1}
  Disk = {d0, d1}
  Value = {v0}
  MaxBallot = 2
  FirstProc = p0
  SecondProc = p1
  Quorum = {{d0}, {d1}}
  MaxOps = 1
  None = None
"""
    write(PRIVATE / "success-small.cfg",
          config(SMALL, spec="StableSpec", properties=("HiddenLiveness",)))
    write(PRIVATE / "success-edge.cfg",
          config(EDGE, properties=("HiddenLiveness",)))
    write(PRIVATE / "robustness-small.cfg",
          config(SMALL, spec="StableSpec", properties=("HiddenLiveness",)))
    write(PRIVATE / "success-medium.cfg",
          config(medium, spec="StableSpec", properties=("HiddenLiveness",)))
    for name, invariant, constants in [
        ("recovery-read", "NoRecoveryRead", EDGE),
        ("phase1", "NoPhase1", EDGE),
        ("written", "NoWritten", EDGE),
        ("read", "NoRead", EDGE),
        ("phase2", "NoPhase2", EDGE),
        ("decision", "NoDecision", EDGE),
        ("failure", "NoCrashed", EDGE),
        ("access-loss", "NoAccessLoss", EDGE),
        ("voluntary-restart", "NoVoluntaryRestart", medium),
        ("conflict-restart", "NoConflictRestart", medium),
        ("recovery-max-bal", "NoRecoveredMaxBal", recovery),
    ]:
        write(PRIVATE / f"reach-{name}.cfg",
              config(constants, invariants=(invariant,)))
    write(PRIVATE / "liveness-candidate.cfg",
          config(EDGE, invariants=(), properties=("HiddenLiveness",)))
    write(PRIVATE / "liveness-required.cfg",
          config(EDGE, invariants=(), properties=("HiddenRequiredFairness",)))
    write(PRIVATE / "liveness-stable.cfg",
          config(EDGE, spec="StableSpec", invariants=(),
                 properties=("StableLeaderProgress",)))
    write(PRIVATE / "liveness-no-finish.cfg",
          config(EDGE, spec="NoFinishFairSpec", invariants=(),
                 properties=("HiddenLiveness",)))
    write(PRIVATE / "invalid-union.cfg",
          config(invalid_union, invariants=("TypeOK",), properties=()))


def make_mutants() -> list[dict]:
    source = ORACLE.read_text()
    transforms = [
        ("union-quorum-assumption", "quorum_threshold", "Replace quorum intersection with a vacuous union test.",
         "negative-disjoint-quorums",
         lambda x: replace_once(x, r"\A Q,R \in Quorum : Q \cap R # {}", r"\A Q,R \in Quorum : Q \cup R # {}")),
        ("recovery-without-quorum", "dropped_guard", "Finish recovery after any one read.",
         "negative-finish-majority-one-disk",
         lambda x: replace_once(x, r"\E Q \in Quorum : Q \subseteq recoveryRead[p]", "recoveryRead[p] # {}")),
        ("recover-by-mbal-tie", "stale_epoch", "Break equal-mbal recovery ties by the minimum bal.",
         "reach-recovery-max-bal",
         lambda x: replace_once(
             replace_once(
                 x,
                 """RecoveryMaxAccepted(p) ==
  IF recoveryRead[p] = {} THEN 0
  ELSE CHOOSE b \\in {acceptedBallot[d][p] : d \\in recoveryRead[p]} :
         \\A d \\in recoveryRead[p] : b >= acceptedBallot[d][p]""",
                 """RecoveryMaxAccepted(p) ==
  0"""),
             "localAcceptedValue' = [localAcceptedValue EXCEPT ![p] = Adopted(p)]",
             "localAcceptedValue' = [localAcceptedValue EXCEPT ![p] = input[p]]")),
        ("wrong-ballot-owner", "stale_epoch", "Allow either processor to use any ballot.",
         "negative-wrong-ballot-owner-p0",
         lambda x: x.replace(r"/\ b \in Ballot /\ Owner(b) = p", r"/\ b \in Ballot", 2)),
        ("start-non-increasing-ballot", "stale_epoch", "Permit reusing the current ballot.",
         "negative-restart-same-ballot",
         lambda x: replace_once(
             replace_once(
                 x,
                 r"/\ b \in Ballot /\ Owner(b) = p /\ b > ballot[p]",
                 r"/\ b \in Ballot /\ Owner(b) = p /\ b >= ballot[p]"),
             """StartBallot(p,b) ==
  /\\ p \\in online /\\ phase[p] \\in {"phase1", "phase2"}
  /\\ b \\in Ballot /\\ Owner(b) = p /\\ b >= ballot[p]
  /\\ started < MaxOps""",
             """StartBallot(p,b) ==
  /\\ p \\in online /\\ phase[p] \\in {"phase1", "phase2"}
  /\\ b \\in Ballot /\\ Owner(b) = p /\\ b >= ballot[p]
  /\\ started <= MaxOps""")),
        ("write-during-recovery", "dropped_guard", "Allow persistent writes in recovery.",
         "negative-write-in-recovery",
         lambda x: replace_once(
             x,
             'WriteBlock(p,d) ==\n  /\\ p \\in online /\\ phase[p] \\in {"phase1", "phase2"}',
             'WriteBlock(p,d) ==\n  /\\ p \\in online /\\ phase[p] \\in {"recovery", "phase1", "phase2"}')),
        ("read-before-write", "split_atomic_action", "Read another block without first writing on that disk.",
         "negative-read-before-write",
         lambda x: replace_once(
             x,
             "ReadBlock(p,d,q) ==\n  /\\ p \\in online /\\ phase[p] \\in {\"phase1\", \"phase2\"}\n  /\\ q \\in Proc \\ {p} /\\ d \\in accessible[p] /\\ d \\in written[p]",
             "ReadBlock(p,d,q) ==\n  /\\ p \\in online /\\ phase[p] \\in {\"phase1\", \"phase2\"}\n  /\\ q \\in Proc \\ {p} /\\ d \\in accessible[p]")),
        ("read-nonlower-promise", "stale_epoch", "Record an equal-or-higher competing promise.",
         "negative-conflicting-read",
         lambda x: replace_once(x, r"/\ promise[d][q] < ballot[p]", r"/\ promise[d][q] >= ballot[p]")),
        ("phase1-partial-disk", "dropped_guard", "Complete a disk without reading every other owner.",
         "negative-split-majority-phase1",
         lambda x: replace_once(x, r"{d \in written[p] : readFrom[p][d] = Proc \ {p}}", "written[p]")),
        ("phase1-always-input", "stale_epoch", "Ignore recovered accepted values.",
         "negative-ignore-recovered-value",
         lambda x: replace_once(x, "localAcceptedValue' = [localAcceptedValue EXCEPT ![p] = Adopted(p)]", "localAcceptedValue' = [localAcceptedValue EXCEPT ![p] = input[p]]")),
        ("phase2-without-quorum", "dropped_guard", "Output before phase two has a completed quorum.",
         "negative-finish-phase2-early",
         lambda x: replace_once(
             x,
             'FinishPhase2(p) ==\n  /\\ p \\in online /\\ phase[p] = "phase2" /\\ HasCompletedQuorum(p)',
             'FinishPhase2(p) ==\n  /\\ p \\in online /\\ phase[p] = "phase2"')),
        ("failure-erases-disk", "omitted_recovery_state", "Erase the failed processor's persistent blocks.",
         "negative-failure-erases-persistence",
         lambda x: replace_once(
             x,
             r"/\ UNCHANGED <<promise,acceptedBallot,acceptedValue,chosenHistory,",
             """/\\ promise' = [d \\in Disk |-> [promise[d] EXCEPT ![p] = 0]]
  /\\ acceptedBallot' = [d \\in Disk |-> [acceptedBallot[d] EXCEPT ![p] = 0]]
  /\\ acceptedValue' = [d \\in Disk |-> [acceptedValue[d] EXCEPT ![p] = None]]
  /\\ UNCHANGED <<chosenHistory,""")),
        ("failure-retains-output", "omitted_recovery_state", "Retain the volatile output across failure.",
         "negative-failure-retains-output",
         lambda x: replace_once(x, r"/\ decision' = [decision EXCEPT ![p] = None]", r"/\ UNCHANGED decision")),
        ("omit-phase2-fairness", "weakened_fairness", "Omit weak fairness for phase-two completion.",
         "liveness-no-phase2-fairness",
         lambda x: replace_once(x, r"/\ \A p \in Proc : WF_vars(FinishPhase1(p)) /\ WF_vars(FinishPhase2(p))", r"/\ \A p \in Proc : WF_vars(FinishPhase1(p))")),
    ]
    records = []
    for mid, kind, description, witness, transform in transforms:
        mutated = transform(source)
        if mutated == source:
            raise RuntimeError(mid)
        dest = MUTANTS / mid
        write(dest / "Solution.tla", mutated)
        shutil.copy2(TASK / "public/edge.cfg", dest / "Solution.cfg")
        write(dest / "submission.json", json.dumps({
            "schema_version": "1.0", "entry_module": "Solution", "mode": "tla",
            "configurations": ["Solution.cfg"], "auxiliary_files": [],
        }, indent=2) + "\n")
        records.append({
            "mutant_id": mid, "kind": kind, "description": description,
            "changed_assumption": description,
            "distinguishing_witness": witness,
            "machine_distinguished": False,
            "audit_result_digest": None,
            "failed_gates": [],
        })
    return records


def main() -> None:
    write(PRIVATE / "traces.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "disk-paxos",
        "witnesses": positive + negative,
    }, sort_keys=False, width=120))
    write(PRIVATE / "fairness-lassos.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "disk-paxos",
        "cases": [
            {"case_id": "no-operation-fairness", "omitted": "all protocol actions", "expected": "recovery may stutter"},
            {"case_id": "no-recovery-read-fairness", "omitted": "RecoveryRead", "expected": "stable leader remains in recovery"},
            {"case_id": "no-write-fairness", "omitted": "WriteBlock", "expected": "stable leader cannot complete a phase"},
            {"case_id": "no-read-fairness", "omitted": "ReadBlock", "expected": "stable leader cannot complete a disk"},
            {"case_id": "no-phase2-fairness", "omitted": "FinishPhase2", "expected": "completed phase two may remain pending"},
        ],
    }, sort_keys=False, width=120))
    make_goldens()
    make_configs()
    records = make_mutants()
    write(PRIVATE / "mutants.yaml", yaml.safe_dump({
        "schema_version": "1.0", "task_id": "disk-paxos", "mutants": records,
    }, sort_keys=False, width=120))


if __name__ == "__main__":
    main()
