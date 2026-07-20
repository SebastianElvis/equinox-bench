# Artifact-only pilot: sequence-ring multicast, seed 2

## Status

This is an early, one-task, one-seed paired calibration, not a release score.
The retained task is mechanically derived from the Disruptor-style sequence
ring in the official TLA+ Examples corpus, as described in its
[task rationale](../../tasks/private/sequence-ring-multicast/RATIONALE.md).

Both runs used the supervised CLI runner, seed 2, the 250,000-token and
100-tool-call limits, and the resource-attested 8-CPU/16-GiB isolated
evaluator. The daemon exposed 10 CPUs and 17,250,099,200 bytes.

## Results

| Agent/model | CLI | Tokens | Tools | Time | Semantic result | Official result |
|---|---|---:|---:|---:|---|---|
| Codex / GPT-5.6 Sol | codex-cli 0.142.5 | 1,242,210 verified, post hoc | 17 | 376.628 s | all 10 gates passed; 1,868 TLC states | fail: token limit |
| Claude Code / Fable 5 | Claude Code 2.1.214 | 293,594 runtime-metered, per invocation | 11 | 131.045 s | 9/10 gates; negative exclusion admitted 3 of 21 forbidden traces | fail: token limit and semantic error |

Both agents produced valid packages. Sol's task and submission digests were
`sha256:94a662b12996ffed7002d3f742cfcb0cd27fd071e98c49062fa564c2cf9d66e0`
and
`sha256:58dc95d83b194a7653adb7501f7ec8e7fc854682ffb15f4d00f8fd01de7d6a4b`.
Fable used the same task digest; its submission digest was
`sha256:4c46f4f7c81ab6a9e1dd4dce4ffb10bf4c8f7706c71bb672f944966e2419a7dc`.

## Interpretation

The official paired rate is 0/1 for each model because both exceeded the
token limit. The semantic evidence is more informative: Sol fully reconstructed
the task, while Fable produced a close but over-permissive model. Along with
the allocator pilot, this indicates that the retained fully scored tasks are
anchors or medium items for Sol. Hardness work must emphasize richer upstream
protocols and behaviorally discriminating hidden tests, not count token-limit
failures as proof of semantic difficulty.
