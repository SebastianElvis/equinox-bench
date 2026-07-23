# Chang–Roberts ring election: Fable 5 seed 1

## Status

This is an early breadth-calibration datapoint for the upstream-derived
`chang-roberts-ring-election-checker` task. It is not an official task verdict
and does not contribute to a 150-task score.

Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 235.861 seconds,
made eight tool calls, and accumulated 267,361 runtime-metered tokens. The
supervisor killed the process between invocations after the 250,000-token
limit was exceeded.

| Field | Result |
|---|---|
| Termination | `token_limit` |
| Agent completed | false |
| Budget compliant | false |
| Candidate SANY/TLC | passed; 1,791 generated and 823 distinct states |
| Oracle behavior in candidate | passed; 364 generated and 137 distinct states |
| Candidate behavior in oracle | passed; 364 generated and 137 distinct states |
| Diagnostic `official_pass` | null |

The bounded sidecar reports `semantic_pass: true` and
`semantic_equivalence_assessed: true`. Thus Fable reconstructed the finite
Chang–Roberts behavior in both directions, but the run fails the planned
mandatory token-budget gate. This makes the task a useful anchor and resource
discriminator, not evidence of semantic hardness. The sidecar does not yet
cover the complete planned safety, liveness, fairness, mutant, robustness, or
multi-configuration suite.

Docker capacity was sufficient: 10 effective CPUs and 17,250,099,200 bytes
were available for the requested 8 CPUs and 16 GiB.

## Reproducibility

The raw artifacts remain excluded from Git. Their SHA-256 hashes are:

- `run.json`: `0d015eb17dbad54872c08571a8c82a95236aa74943307811a04665093f38a09f`
- `semantic-small.json`: `edf0a3d0ae2755e88de9d7edaf8aa96678edacb129f96fc0a536e23717773f2c`
- `trajectory.jsonl`: `81ae3240bb1adb9529cd443398a8173e4525d658410c7a3e2ba372af2a905a52`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Solution.tla`: `9121e8242c961d58b460d3442e5b2b04dd22db32211671f69fcc8364cc03d901`
- submitted `Solution.cfg`: `96cda56d223cb61a23c43e54a97eedadce64f6d95ef5fb7cfafe76e7dc8c5507`

This single selected-task run cannot establish the benchmark-wide sub-40%
target. It does confirm that early calibration is operational on newly mapped
tasks and that easy semantic anchors can still fail the declared resource
contract.
