# SDP zero-trust access: Fable 5 seed 1

This is an early build diagnostic for the new SDP replacement task. It is not
an official semantic score.

Claude Code 2.1.216 with Claude Fable 5 ran for 2,700.245 seconds. It used
214,821 measured tokens and eight tool calls. The runner stopped it at the
45-minute wall-time limit. The workspace did not contain a top-level
`Solution.tla`, so package validation and semantic comparison could not run.

The requested 8 CPUs and 16 GB memory were available. The result is therefore
a task/agent completion failure, not a capacity failure. It does not prove
semantic hardness because SDP still has an evaluator binding gap for constants
inherited through the upstream model-checking wrapper.

The compact record is
[`early-sdp-fable-seed1.json`](../../registry/early-sdp-fable-seed1.json).
It stores hashes of the local run record, trajectory, and empty stderr log.
