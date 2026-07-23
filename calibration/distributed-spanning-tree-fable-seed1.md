# Distributed spanning tree: Fable 5 seed 1

## Status

This is an early calibration datapoint for the upstream-derived
`distributed-spanning-tree` task, not an official complete-set score.

Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 261.399 seconds,
made six tool calls, and used 251,972 runtime-metered tokens. It was terminated
after exceeding the 250,000-token limit by 1,972 tokens.

The generated `Solution.tla` passed SANY. The agent did not supply a candidate
configuration, so the public TLC diagnostic was not attempted; the hidden
bounded sidecar uses the task's source-audited finite environment and passed
both directions:

| Gate | Result |
|---|---|
| Oracle behavior in candidate | 396 generated / 26 distinct / depth 9 |
| Candidate behavior in oracle | 396 generated / 26 distinct / depth 9 |
| Bounded semantic result | pass |
| Mandatory token result | fail |

The task is therefore semantically solvable by Fable at this finite scope but
is not an eligible benchmark pass because the resource gate is mandatory.
This marks it as an anchor/resource discriminator rather than a hard semantic
task. Full liveness, fairness, mutants, robustness, and multi-scope gates are
not represented by this sidecar.

Raw artifacts remain excluded from Git. Their SHA-256 hashes are:

- `run.json`: `89b3c577ca055012ec01b38925dc30d4ac9488523a0f61627af756215af5b3b0`
- `semantic-small.json`: `f11b5820aa329f25d050339a987ee043aa52a9f09cfe07a237912777bec5722f`
- `trajectory.jsonl`: `53135ced12b71499841985bdae2ba442472ad30215cf9976205b69748c4e0eaf`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Solution.tla`: `940787df190b684801ff185a46b229f9eea984d90e17a6315363f7b8cb2d3f62`

This single selected-task run cannot establish the benchmark-wide sub-40%
target.
