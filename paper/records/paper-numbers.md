# Verified numbers for the paper rewrite

Every number here comes from `.context/eval-full/*/*/run.json`, fixed on
2026-07-29. Regenerate with `uv run python /tmp/aggregate.py`. The machine
summary is `.context/evaluation-summary.txt` and the per-run record is
`.context/evaluation-runs.json`.

## Dataset (dataset/metadata.yaml summary block)

- 207 committed task packages.
- Three suitability properties: `source_record` 201 satisfied / 6 unknown;
  `bounded_execution` 97 satisfied / 110 not_satisfied; `task_definition`
  81 satisfied / 126 unknown.
- 16 packages support a score. A package supports a score when it satisfies
  bounded execution and task definition, and also contains the behavior contract
  and the finite configuration that the evaluator reads.

## Scored task set

- 16 tasks, 10 distinct repositories, 9 categories.
- 6 of 16 import from `tlaplus/Examples`; the other 10 come from 9 further
  repositories.
- 11 concurrent, 5 distributed.

## Runs

- 4 agent and language-model configurations x 16 tasks x 2 seeds = 128 runs.
- Terminations: 127 `completed`, 1 `wall_time_limit`.
- 5 runs contain an evaluator infrastructure error. The report excludes them
  from the denominator.
- 123 eligible runs. 73 pass every mandatory check.
- Solve rate 59.3% (73/123).
- Median run 302 s. Total agent time 17.6 h. Median tokens 51,658; maximum
  378,280.

## Per language-model configuration (eligible / passed / rate)

| language model | eligible | passed | rate |
|---|---|---|---|
| claude-opus-5 | 31 | 20 | 64.5% |
| gpt-5.6-sol | 31 | 19 | 61.3% |
| gpt-5.6-terra | 30 | 17 | 56.7% |
| claude-sonnet-5 | 31 | 17 | 54.8% |

## Per check (runs that fail it / runs where it is the only failure)

| check | fails | sole cause |
|---|---|---|
| package_build | 2 | 0 |
| execution | 2 | 0 |
| multiple_state | 2 | 0 |
| required_behavior | 24 | 0 |
| extra_behavior | 44 | 20 |

`extra_behavior` fails about twice as often as `required_behavior`.
A candidate that permits behavior the source module forbids is the dominant failure.

## Cumulative check results, percent of eligible runs for each language model

Check order: package_build, execution, multiple_state, required_behavior,
extra_behavior. The saved input file uses the legacy check names. The report
reader maps them to these current names.

| language model | c1 | c2 | c3 | c4 | c5 |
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

The tasks form three outcome groups. Eight tasks pass every eligible run. Five
tasks pass none. Three tasks have mixed results.

## The five never-solved tasks

Every failure occurs at a behavior-comparison check, never at package build.
Four independent language-model configurations fail the same way. For example,
all 8 eligible runs of
`azure-cow-btree-crash-consistency` fail `extra_behavior` alone. Two
explanations remain and the records do not separate them: the task is hard,
or the prompt does not state a constraint that the source module enforces.

## Infrastructure errors (5, excluded from the denominator)

All 5 occur on the two `kame-*` tasks. Each reports that the evaluator could not
complete `required_behavior` and `extra_behavior`. That is why
`kame-orphan-chain-adoption` has 4 eligible runs and
`kame-separate-counts-orphan-chain` has 7.

## Candidate submission errors (6, eligible failures)

These are packaging faults in the candidate, not protocol faults:
undeclared files (3), unsupported files such as `Solution.dot` and
`probe.dump` (2), and a missing `submission.json` (1). 5 of the 6 come from
`claude-sonnet-5`.
