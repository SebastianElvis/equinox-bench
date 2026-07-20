# Phased bidirectional election refreeze

Date: 2026-07-20

## Frozen contract

The normalized task digest is
`sha256:61644cac579ff143b501fc6e298bfa16ee98b6e62dcfaf062cba82974d2c4f08`.
The direct oracle submission is pinned in `private/checks.yaml` at
`sha256:d35314e8a51ee247f45cb48b3c10b07040826d5f692c76d0b3cca01c91cb50ba`.
Contract linting checks five closed aliases and four observable variables
without an issue, and the evaluator API audit accepts all 14 hidden
configurations.

The source and selection rationale remain the task-local
`RATIONALE.md`. The task is newly authored from Hirschberg and Sinclair's
phased bidirectional extrema-finding algorithm:
<https://doi.org/10.1145/359024.359029>.

## Executable evidence

All 20 positive and 20 negative traces replay against the oracle. All 12
retained mutants were freshly scored at the common pre-normalization digest
`sha256:830d0bb5365c5ac4ef89c4f74556782ee0a178a1d6dda1507a31c1f38157e823`
and all 12 were killed. The normalized digest recorded in every mutant audit
record is the frozen task digest above. Four fairness/lasso cases cover full
weak fairness, unfair initial stuttering, omitted launch fairness, and omitted
probe-turn fairness.

The refreeze also repaired a hidden-evaluator defect found by a controlled
candidate-property test. `HiddenSafety` formerly included the candidate's
`Safety` operator, so `Safety == FALSE` contaminated five gate families. The
hidden checker now states message well-formedness, leader uniqueness,
leader soundness, and cleanup independently. At the frozen digest, a direct
copy changing only `Safety` to `FALSE` fails only `safety`; a copy changing
only `Liveness` to `FALSE` fails only `liveness`.

## Genuine PlusCal parity

`examples/submissions/phased-bidirectional-election/pluscal/Solution.tla`
contains a genuine PlusCal algorithm and its pinned-translator output. Eight
disjoint tagged process families map one-to-one to `Launch`,
`SuppressProbe`, `ForwardProbe`, `TurnProbe`, `ReturnProbe`, `ForwardReply`,
`AcceptReply`, and `DiscardReply`. Each loop has one label, so the translation
introduces no program-counter variable or projected intermediate state.
Record-valued messages are selected nondeterministically inside the same
atomic process step. The required wrappers only supply the tagged process
identifier; they do not merge or split actions.

Direct TLA+ and PlusCal both pass all ten gate families locally and in the
pinned networkless evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
Both explore exactly 179,440 aggregate distinct states.

| Evidence | Submission digest | File SHA-256 |
|---|---|---|
| Direct local | `sha256:d35314e8a51ee247f45cb48b3c10b07040826d5f692c76d0b3cca01c91cb50ba` | `3bb3068e4e097cdfc75eccc9e6afaed7827afaf419e2f2eb57b510d6f9c880dc` |
| PlusCal local | `sha256:e6d52ad5c55e2bdbae8e4257a3f91bec91cac4c30ac8f8cd14275323190fa915` | `413e8bffbed4844addb8ae2d713b2a2562c8bf56ea7b76c23c1a7c774e5a94fb` |
| Direct Docker | `sha256:d35314e8a51ee247f45cb48b3c10b07040826d5f692c76d0b3cca01c91cb50ba` | `5c24faff3f73c281bea730bd6a5e5552717ad9a8a61d0d00d738b8aac8e1cd53` |
| PlusCal Docker | `sha256:e6d52ad5c55e2bdbae8e4257a3f91bec91cac4c30ac8f8cd14275323190fa915` | `779736e172cc524ac6f56a331243624d778b48b600d3e2d0b234a7a40b03096a` |
| False safety control | `sha256:d22209d71776aef6b29af4b710caae36533d879bab03cdb63cbd4efa05460ee6` | `12f771c81e4ca1c1cdd6f06c94768e96643ffd7bb3e98c8c8af27741dbc801ce` |
| False liveness control | `sha256:f9dbe756afe94ab3634717c88bb664b1cceab2ac4de650c3f022db85418449b4` | `7aeffe285d781499f462e48e705916a23a67407704d5fe3f968a4d625bc6f47a` |

The mutant audit file SHA-256 is
`8644c3f89d8d1db1a02dc3d5c25c95e4ea1d5e28211a47a893274f2189e4ac15`;
the trace audit file SHA-256 is
`67064006e2e2da02fb97110cbb8c98a7e41ee0f4c1c6a6823abb1994150c62eb`.
