# Verified numbers for the paper rewrite

Every number here comes from `.context/eval-full/*/*/run.json`, frozen on
2026-07-29. Regenerate with `uv run python /tmp/aggregate.py`. The machine
summary is `.context/evaluation-summary.txt` and the per-run record is
`.context/evaluation-runs.json`.

## Corpus (dataset/metadata.yaml summary block)

- 207 committed task packages.
- Three suitability properties: `source_record` 201 satisfied / 6 unknown;
  `bounded_execution` 97 satisfied / 110 not_satisfied; `task_definition`
  81 satisfied / 126 unknown.
- 16 packages support a score. A package supports a score when it satisfies
  bounded execution and task definition, and also holds the semantic contract
  and the finite configuration that the oracle reads.

## Scored task set

- 16 tasks, 10 distinct repositories, 9 categories.
- 6 of 16 import from `tlaplus/Examples`; the other 10 come from 9 further
  repositories.
- 11 concurrent, 5 distributed.

## Runs

- 4 agent-model pairs x 16 tasks x 2 seeds = 128 runs.
- Terminations: 127 `completed`, 1 `wall_time_limit`.
- 5 runs record an evaluator (infrastructure) error and leave the denominator.
- 123 eligible runs. 73 pass every mandatory gate.
- Solve rate 59.3% (73/123).
- Median run 302 s. Total agent time 17.6 h. Median tokens 51,658; maximum
  378,280.

## Per model (eligible / passed / rate)

| model | eligible | passed | rate |
|---|---|---|---|
| claude-opus-5 | 31 | 20 | 64.5% |
| gpt-5.6-sol | 31 | 19 | 61.3% |
| gpt-5.6-terra | 30 | 17 | 56.7% |
| claude-sonnet-5 | 31 | 17 | 54.8% |

## Per gate (runs that fail it / runs where it is the only failure)

| gate | fails | sole cause |
|---|---|---|
| package_build | 2 | 0 |
| execution | 2 | 0 |
| non_vacuity | 2 | 0 |
| under_specification | 24 | 0 |
| over_specification | 44 | 20 |

`over_specification` fails about twice as often as `under_specification`.
A candidate that admits behavior the upstream forbids is the dominant failure.

## Cumulative gate survival, percent of that model's eligible runs

Gate order: package_build, execution, non_vacuity, under_specification,
over_specification.

| model | g1 | g2 | g3 | g4 | g5 |
|---|---|---|---|---|---|
| claude-opus-5 | 96.8 | 96.8 | 96.8 | 83.9 | 64.5 |
| claude-sonnet-5 | 83.9 | 83.9 | 83.9 | 67.7 | 54.8 |
| gpt-5.6-sol | 100.0 | 100.0 | 100.0 | 80.6 | 61.3 |
| gpt-5.6-terra | 93.3 | 93.3 | 93.3 | 70.0 | 56.7 |

## Per task (passed / eligible)

| task | passed/eligible |
|---|---|
| aiorwlock-current-production | 8/8 |
| byzantine-paxos-consensus | 8/8 |
| reusable-thread-barrier-core | 8/8 |
| simple-resource-allocator | 8/8 |
| spanning-tree-all-topologies | 8/8 |
| spanning-tree-topology | 8/8 |
| synchronous-termination-abstraction | 8/8 |
| turso-sqlite-wal-transactions | 8/8 |
| kayadb-wal-crash-recovery | 5/8 |
| scalecube-static-lease-election | 3/8 |
| cactus-double-buffer | 1/8 |
| azure-cow-btree-crash-consistency | 0/8 |
| hazmat-secret-store-recovery | 0/8 |
| minimalstdlib-lockfree-skiplist-reclamation | 0/8 |
| kame-separate-counts-orphan-chain | 0/7 |
| kame-orphan-chain-adoption | 0/4 |

Outcomes are bimodal: 8 tasks pass every eligible run, 5 tasks pass none, and
3 tasks are mixed.

## The five never-solved tasks

Every failure sits at a containment gate, never at package build. Four
independent models fail the same way, for example all 8 eligible runs of
`azure-cow-btree-crash-consistency` fail `over_specification` alone. Two
readings remain open and the records do not separate them: the task is hard,
or the prompt does not state a constraint that the upstream module enforces.

## Infrastructure errors (5, excluded from the denominator)

All 5 sit on the two `kame-*` tasks. Each reports that the evaluator could not
complete `under_specification` and `over_specification`. That is why
`kame-orphan-chain-adoption` has 4 eligible runs and
`kame-separate-counts-orphan-chain` has 7.

## Candidate submission errors (6, eligible failures)

These are packaging faults in the candidate, not protocol faults:
undeclared files (3), unsupported files such as `Solution.dot` and
`probe.dump` (2), and a missing `submission.json` (1). 5 of the 6 come from
`claude-sonnet-5`.
