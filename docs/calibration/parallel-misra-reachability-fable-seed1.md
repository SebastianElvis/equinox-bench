# Parallel Misra reachability: Fable 5 seed 1

## Status

This is an early calibration datapoint for the upstream-derived
`parallel-misra-reachability` task, not an official complete-set score.

Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 612.098 seconds,
made four tool calls, and used 281,715 runtime-metered tokens. It was
terminated after exceeding the mandatory 250,000-token limit and produced no
`Solution.tla`.

The candidate package is therefore invalid and the requested semantic sidecar
correctly failed closed. Under the planned benchmark criterion this seed fails
both the resource and package/build gates; semantic equivalence is unassessed.
Docker capacity was sufficient at 10 effective CPUs and 17,250,099,200 bytes
for the requested 8 CPUs and 16 GiB.

Raw artifacts remain excluded from Git. Their SHA-256 hashes are:

- `run.json`: `e6b9a4de0b59f0fb7969bd60a82f57bea73c2e160d5f6d8ba9bdbeb0eea03665`
- `trajectory.jsonl`: `af45122c8ed7f156ff36a83f2628f32b8d69abbcc133b6e43b7593e88d2ce35c`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

This selected-task failure cannot establish the benchmark-wide sub-40%
target. It does show that the upstream Parallel Misra task is not trivially
packaged by Fable under the declared resource contract.
