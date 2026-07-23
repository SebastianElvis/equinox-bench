# Artifact-only pilot: priority message resource pool, seed 1

## Status

This is an early, one-task, one-seed calibration record. It is not a benchmark
score and it does not establish the release-wide less-than-40% condition.

The task is the retained `priority-message-resource-pool` private package. Its
oracle is mechanically derived from Stephan Merz's resource-allocator case
study in the official TLA+ Examples repository, pinned at commit
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. The task rationale documents the
source mapping and why the protocol was selected:

- [local task rationale](../../tasks/private/priority-message-resource-pool/RATIONALE.md)
- [pinned upstream allocator artifact](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator)
- [pinned executable implementation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla)

Both trajectories used the official supervised CLI runner, seed 1, the
250,000-token and 100-tool-call limits, and an evaluator container with no
network. The evaluator image digest was
`sha256:40032db6f50d4eaa0b79c8ca6a66567e156347a965da623dde33341d88bcd8d0`.
The resource preflight attested 10 effective CPUs and 17,250,099,200 effective
bytes against the requested 8 CPUs and 17,179,869,184 bytes.

## Results

| Agent/model | CLI | Tokens | Tools | Time | Package | Semantic result | Official result |
|---|---|---:|---:|---:|---|---|---|
| Codex / GPT-5.6 Sol | codex-cli 0.142.5 | 1,298,048 verified, post hoc | 18 | 614.257 s | valid | all 10 gates passed; 57,180 TLC distinct states | fail: token limit |
| Claude Code / Fable 5 | Claude Code 2.1.214 | 279,546 runtime-metered, per invocation | 10 | 357.201 s | invalid: no `submission.json` | not measured | fail: token limit and invalid submission |

The Codex submission passed package/build, execution, non-vacuity, positive
inclusion, negative exclusion, under-specification, over-specification, safety,
liveness, and robustness. Its task digest was
`sha256:e2378dd8393934710326cd8f03ec1ef27ed11df67981904727c120869c2ddeb1`;
its submission digest was
`sha256:263d0935a774980696b5a5f9b2f9bc8e3a9a88610adcf2fa5d26f064ca732fab`.

## Interpretation

The paired official pilot rate is 0/1 for each model because budget compliance
is a mandatory condition. That number must not be interpreted as semantic task
difficulty. GPT-5.6 Sol reconstructed a behaviorally equivalent specification
after exceeding the token budget by more than five times. This task is
therefore an anchor/easy-semantic item for Sol under the current prompt and
oracle, while the run also demonstrates that the resource limit is meaningful.

Fable 5's semantic ability on this task remains unknown because it produced no
valid submission. More tasks and seeds are required to separate model
capability from packaging and budget failures. Calibration will continue early
on the retained upstream-derived fully scored tasks while the 150-task artifact
breadth corpus is filled.
