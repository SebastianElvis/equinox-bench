# Azure buffer-pool wedge breadth calibration, seed 1

Date: 2026-07-21

This early calibration used the upstream-derived
`azure-bufferpool-wake-before-release-wedge` task and the published
45-minute / 250,000-token / 100-tool-call limits. Both launches passed the
8-CPU / 16-GiB Docker resource preflight. Agents received only the structured
natural-language task and local TLA+ reference.

## Fable 5 result

Claude Code 2.1.214 with Fable 5 was terminated between invocations after
292,442 runtime-metered tokens, 766.105 seconds, and four tool calls. It did
not create `Solution.tla` or any other submission file. The build diagnostic
therefore failed closed with:

```text
candidate must contain exactly one top-level Solution.tla
```

The separate network-disabled semantic invocation returned the same
fail-closed package error. No behavioral comparison occurred:
`semantic_equivalence_assessed: false`, `semantic_score: null`, and
`official_pass: null`.

Under the planned all-mandatory-gates benchmark rule this is a failed attempt:
the token and package gates fail before semantic evaluation. The breadth
prototype does not yet assign an official verdict, so this report preserves
its null fields.

## Sol launch

The matched Codex 0.142.5 / GPT-5.6 Sol seed did not reach model generation.
The provider rejected the request immediately because the account usage limit
was exhausted. The runner stopped after 4.778 seconds with zero tokens, zero
tool calls, an empty submission, `termination_reason: agent_error`, and
`eligible_for_official_score: false`.

This is an ineligible provider-capacity failure, not a task failure. It must
be rerun in the same model/seed slot after capacity becomes available and
does not enter any denominator.

## Interpretation

Fable has now failed the mandatory resource/package gates on both current
hard breadth pilots (VSR Revisited and this Azure wedge), so its observed
hard-pilot package success is 0/2. That fraction is a diagnostic, not a
150-task score: the sample is selected, has only one seed per task, and the
prototype does not yet implement every official gate. No corresponding
two-task Sol fraction is reported because this task's Sol launch is
ineligible.
