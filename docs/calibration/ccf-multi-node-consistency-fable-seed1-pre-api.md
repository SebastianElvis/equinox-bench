# CCF multi-node consistency: Fable 5 seed 1 pre-API diagnostic

## Status

This is an early resource diagnostic for the upstream-derived
`ccf-multi-node-consistency` task, not an official task result or a semantic
score.

Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 1,394.584 seconds,
made four tool calls, and used 288,598 runtime-metered tokens. It was
terminated after exceeding the mandatory 250,000-token limit, so the run
fails the resource gate. The generated `Solution.tla` passed SANY.

The bounded semantic sidecar is deliberately excluded. The archived prompt
required `MCNextMultiNodeAction` but did not require the candidate-level
`Next` operator expected by the semantic contract. The candidate followed
that interface, and both wrapper directions stopped at SANY with `Unknown
operator: Next`. This is a prompt/API defect, not evidence that the candidate
semantics pass or fail.

Commit `1a60960` aligned the current prompt by requiring candidate `Init` and
`Next` and explaining their relationship to the upstream operators. A fresh
Fable run against that aligned prompt is required before this task can
contribute any semantic or official benchmark result.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `31d0629e74e07b2e9122436c671dc7fa31fbb19e666d1208a7559a75d701dc0f`
- `semantic-small.json`: `bce3d5f2c5ecf9f27d3e755c7b61a18da08329b1e2a8bc08b27bb265a96487cf`
- `trajectory.jsonl`: `033ec4ab52c4515de166b9d69737f6ea382d877aa59a7943761865474ddebce8`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Solution.tla`: `393dca66da313059bc43451bda1a2cf2d64d402237191e5bdae18d9f1a94621b`

This selected-task resource failure cannot establish the benchmark-wide
sub-40% target.
