"""Derive every reported number from the run records and the score files.

One rule produces every figure in the paper, so the text cannot drift from the
records. Token totals are recomputed from the archived trajectory, because an
early run recorded them under a superseded accounting rule.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / ".context" / "eval"
SCORES = REPO / ".context" / "eval-scores"

REFINEMENT = ("chang-roberts-election", "priority-message-resource-pool",
              "sequence-ring-multicast", "transaction-commit")
REFERENCE_FREE = ("readers-writers-fifo", "ring-credit-termination")
AGENTS = ("claude-opus-5", "claude-sonnet-5", "gpt-5.6-sol", "gpt-5.6-terra")
# The gate order is the strictness ladder that RQ2 reports.
GATES = ("package_build", "execution", "non_vacuity", "positive_inclusion",
         "negative_exclusion", "under_specification", "over_specification",
         "safety", "liveness", "robustness")


def cohort(task: str) -> str:
    return "refinement" if task in REFINEMENT else "reference-free"


def tokens_from_trajectory(path: Path) -> int | None:
    """Recompute the accounting total: fresh input, cache creation, output."""

    if not path.is_file():
        return None
    claude, codex = 0, 0
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        usage = (event.get("message") or {}).get("usage") or {}
        if usage:
            claude += sum(
                int(usage.get(field, 0) or 0)
                for field in ("input_tokens", "cache_creation_input_tokens", "output_tokens")
            )
        usage = event.get("usage") if event.get("type") == "turn.completed" else None
        if isinstance(usage, dict):
            fresh = max(0, int(usage.get("input_tokens", 0) or 0)
                        - int(usage.get("cached_input_tokens", 0) or 0))
            codex = max(codex, fresh
                        + int(usage.get("output_tokens", 0) or 0)
                        + int(usage.get("reasoning_output_tokens", 0) or 0))
    return codex or claude or None


def load() -> list[dict]:
    records = []
    for run in sorted(RUNS.glob("*/*-task")):
        record_path = run / "run.json"
        if not record_path.is_file():
            continue
        record = json.loads(record_path.read_text(encoding="utf-8"))
        model = run.parent.name
        score_path = SCORES / f"{model}--{run.name}.json"
        score = json.loads(score_path.read_text(encoding="utf-8")) if score_path.is_file() else None
        records.append({
            "model": model,
            "task": record["task_id"],
            "cohort": cohort(record["task_id"]),
            "seed": record.get("run_seed"),
            "termination": record.get("termination_reason"),
            "tokens": tokens_from_trajectory(run / "trajectory.jsonl") or record.get("tokens_used"),
            "tool_calls": record.get("tool_calls"),
            "duration": record.get("duration_seconds"),
            "scored": score is not None,
            "passed": None if score is None else bool(score.get("passed")),
            "gates": {} if score is None else {
                gate["gate"]: bool(gate["passed"]) for gate in score.get("gates", [])
            },
        })
    return records


def main() -> None:
    records = load()
    scored = [r for r in records if r["scored"]]
    print(f"runs with a record: {len(records)}   scored: {len(scored)}\n")
    if not scored:
        print("no score files yet")
        return

    print("== RQ1: pass@1 per agent and cohort ==")
    for agent in AGENTS:
        line = f"  {agent:16s}"
        for name in ("refinement", "reference-free"):
            subset = [r for r in scored if r["model"] == agent and r["cohort"] == name]
            if subset:
                rate = 100.0 * sum(r["passed"] for r in subset) / len(subset)
                line += f"  {name}={rate:5.1f}% (n={len(subset)})"
        print(line)

    print("\n== RQ2/RQ4: strictness ladder, share of scored runs passing each gate ==")
    print(f"  {'gate':22s} " + "".join(f"{a[:12]:>13s}" for a in AGENTS))
    for gate in GATES:
        row = f"  {gate:22s} "
        for agent in AGENTS:
            subset = [r for r in scored if r["model"] == agent and gate in r["gates"]]
            row += f"{100.0*sum(r['gates'][gate] for r in subset)/len(subset):12.1f}%" if subset else f"{'-':>13s}"
        print(row)

    print("\n== RQ2: first failing gate ==")
    first_fail = defaultdict(int)
    for record in scored:
        for gate in GATES:
            if gate in record["gates"] and not record["gates"][gate]:
                first_fail[gate] += 1
                break
        else:
            first_fail["(passed all)"] += 1
    for gate, count in sorted(first_fail.items(), key=lambda kv: -kv[1]):
        print(f"  {gate:22s} {count:3d}")

    print("\n== RQ3: pass@1 by task ==")
    for task in REFINEMENT + REFERENCE_FREE:
        subset = [r for r in scored if r["task"] == task]
        if subset:
            rate = 100.0 * sum(r["passed"] for r in subset) / len(subset)
            print(f"  {task:32s} {cohort(task):15s} {rate:5.1f}% (n={len(subset)})")

    print("\n== pass@3: task solved by at least one of three seeds ==")
    for agent in AGENTS:
        solved = total = 0
        for task in REFINEMENT + REFERENCE_FREE:
            seeds = [r for r in scored if r["model"] == agent and r["task"] == task]
            if len(seeds) == 3:
                total += 1
                solved += any(r["passed"] for r in seeds)
        if total:
            print(f"  {agent:16s} {100.0*solved/total:5.1f}% over {total} tasks with three seeds")

    print("\n== budget ==")
    for agent in AGENTS:
        subset = [r for r in records if r["model"] == agent and r["tokens"]]
        if subset:
            values = sorted(r["tokens"] for r in subset)
            over = sum(1 for v in values if v > 250_000)
            print(f"  {agent:16s} median={values[len(values)//2]:>8,}  max={values[-1]:>9,}  "
                  f"over the 250k accounting limit: {over}/{len(values)}")
    terminations = defaultdict(int)
    for record in records:
        terminations[record["termination"]] += 1
    print(f"  terminations: {dict(terminations)}")


if __name__ == "__main__":
    main()
