# Readers–writers lock: Fable 5 seed 1

## Result

This is a selected-task calibration result, not a benchmark-wide score.
Claude Code 2.1.214 with `claude-fable-5`, seed 1, ran for 159.140 seconds,
made eight tool calls, and used 272,554 runtime-metered tokens. It exceeded
the mandatory 250,000-token limit and was terminated with `token_limit`.

The candidate nevertheless passed SANY, its own TLC configuration, and both
bounded semantic-refinement directions against the pinned upstream
readers–writers model. Each refinement check explored 81,201 generated and
21,527 distinct states to depth 13. This is therefore a mandatory resource
failure and a resource-independent bounded semantic success. It classifies
the task as an anchor rather than evidence of semantic hardness. Because the
run did not satisfy the resource budget, `official_pass` and
`semantic_score` remain null.

Raw artifacts remain excluded from Git. Their verified SHA-256 hashes are:

- `run.json`: `3a766f87446b33e3c9dca9a0ba749459e4466bbed575d8ec5315560f8b534f7b`
- `semantic-small.json`: `6832defd63c832cd2bd219ac6a7ec9798fa5622af32d36bb6fa04773c2ac5f91`
- `trajectory.jsonl`: `3ed25abf230f113c2be81b9d6448af574548019770f38a0b0876499a3c962149`
- `stderr.log` (empty): `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- submitted `Solution.tla`: `015277e2e8f6627614c882a6218d7dfc0ca27b2d08d1b99390e0de8fb0bd7807`
- submitted `Solution.cfg`: `4d8d1af8115134d2e782402c3057e983092b3a6b72ed157a249fca7f90b6deb3`
