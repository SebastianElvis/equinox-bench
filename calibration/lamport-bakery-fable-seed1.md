# Lamport Bakery: Fable 5 seed 1

## Status

This is an early breadth-calibration datapoint for the upstream-derived
`lamport-bakery-model-checker` task. It is not an official complete-set score.

Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 600.444 seconds,
made four tool calls, and accumulated 292,869 runtime-metered tokens. The
supervisor killed the process after the 250,000-token limit was exceeded. No
`Solution.tla` was produced.

| Field | Result |
|---|---|
| Termination | `token_limit` |
| Agent completed | false |
| Budget compliant | false |
| Candidate package | invalid; `Solution.tla` missing |
| Semantic equivalence | not assessed |
| Diagnostic `official_pass` | null |

The batch command requested a semantic sidecar, which correctly failed closed
because there was no candidate to score. That orchestration status does not
erase the underlying mandatory-gate result: under the planned benchmark
criterion this seed fails both the token budget and package/build gate.
Docker capacity was sufficient at 10 effective CPUs and 17,250,099,200 bytes
for the requested 8 CPUs and 16 GiB.

## Reproducibility

Raw run artifacts remain excluded from Git. Their SHA-256 hashes are:

- `run.json`: `93bf569b8d9c49c91793308ad168bfe46523609e84385c394939822431895780`
- `trajectory.jsonl`: `0c3b3392062ef1344aff89e1a977e8f0b1873da15246709b0f29af5a7aa36254`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

This selected-task failure cannot establish the benchmark-wide sub-40%
target. It does show that the source-backed Bakery task is not trivially
packaged by Fable within the declared resource contract.
