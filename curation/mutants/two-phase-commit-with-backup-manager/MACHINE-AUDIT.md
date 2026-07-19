# Two-phase commit with backup manager machine audit

## Frozen package

- Final task digest:
  `sha256:5029c5c968e1a1371112cc71e6c29a1341be1afb2099196d6647c11f11be6a6d`
- Evaluator source commit: `164023f`
- Evaluator: `tlabench` 0.1.0, pinned networkless Docker execution, eight workers
- TLA+ tools: TLC 2.19, revision `5a47802`
- Runtime: OpenJDK 26.0.1

The final runs used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

## Golden and trace evidence

The direct TLA+ oracle and independently authored genuine PlusCal model pass
all ten mandatory gates at the frozen digest. Each reports 1,242 distinct TLC
states.

| Artifact | Result digest | Submission digest |
|---|---|---|
| Direct TLA+ | `sha256:80f572548fed392828e7c589129e12c6de1baa2093c5123182eaf11a68c0de34` | `sha256:c3420fcadd03a8649bde110ff5588255f336ea8b717d0742746ceda190bc4c1b` |
| PlusCal | `sha256:cf1dcee930a1abac55132a1c623f529a5c52a42b8b37ae85c4b1e5284365aeda` | `sha256:94fe283139554bd8d46b1e420020171b9398ba550f22e6b3d880dcbb5f3d78bd` |

Both validate the same 20 positive and 20 distinct negative traces. Their
trace-audit files are byte-identical with digest
`sha256:48b509e0c76f61b0fd6f22635002ad788fc3efd05acb617c6988e09573749d15`.

Candidate `Safety` and `Liveness` are checked diagnostically. Four
fairness/lasso cases cover full fairness, an unfair initial stutter, missing
worker application fairness, and missing standby fairness.

## Mutant evidence

All 12 retained semantic mutants are killed. The normalized audit digest is
`sha256:03a1d1c0ca601295bb9b9eeefeb136e77e63234893d2efe906e79fc38fb716d5`.
Every record binds its result and submission digest to evaluated task digest
`sha256:3ff4a54fb8ab8ca07a8a65b1cf3457cca3184b72ed1e6a6f61bc50266c4ac641`
and records the post-normalization frozen digest above. The digest transition
is solely the insertion of those records into `private/mutants.yaml`.
