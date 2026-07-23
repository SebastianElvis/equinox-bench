# Chameneos bounded semantic operator-override calibration

Date: 2026-07-21

## Problem exposed by the v1 probe

The committed smallest-ten gold probe used the exact imported
`Chameneos.tla` root and an exact candidate differing only in the outer module
header. SANY passed, but TLC generated no initial state because the imported
configuration's finite overrides for `Faded` and `MeetingPlaceEmpty` applied
only to the root module. The semantic evaluator instead instantiated both
`Chameneos` and `Solution` inside a refinement wrapper, leaving each
source-defined unbounded `CHOOSE` active.

This was an evaluator/configuration infrastructure limitation, not a semantic
mismatch. The source SHA-256 was and remains
`0e709f85c9fd764e8410fd57201b5c0900eb5bcb881168709c2376e921b29b32`.

## Narrow evaluator extension

`ObservableSemanticContract` now supports an explicit
`nullary_operator_overrides` mapping. Each entry audits:

- the exact nullary source operator to override; and
- the exact finite TLC model value expected on the right-hand side of its
  task-local configuration assignment.

The feature does not place source-defined operators in an ordinary
`INSTANCE ... WITH` clause: TLA+ permits that clause to substitute declared
constants and variables, not definitions such as `Faded`. Instead the
evaluator:

1. validates that every audited override has exactly one unqualified `=`
   assignment with the expected identifier-valued model value;
2. rewrites only the wrapper-level binding name to a collision-resistant
   `SemanticOverride_...` constant;
3. emits TLC module-qualified overrides for both exact instantiated modules,
   for example
   `Faded <- [Chameneos] SemanticOverride_Faded` and
   `Faded <- [Solution] SemanticOverride_Faded`; and
4. retains ordinary contract constants and variables in both `INSTANCE`
   substitutions as before.

The wrapper binding rename is necessary because TLC rejects an identifier
that appears on the right side of `<-` after appearing on its left. It does
not alter an imported module, candidate module, transition, guard, property,
or task scope.

The evaluator fails before SANY or TLC when an operator override is missing,
duplicated, uses `<-` rather than the narrow identifier-valued `=` form, has a
different model value, is present but undeclared by the contract, collides
with a constant, variable, operator, module, wrapper-reserved name, or
generated binding, or lacks a unique explicit instantiated-module list.

## Permanent Chameneos sidecar

The task-local contract covers the complete declared surface:

- constants `M` and `N`;
- variables `chameneoses`, `meetingPlace`, and `numMeetings`; and
- audited nullary overrides `Faded = Faded` and
  `MeetingPlaceEmpty = MeetingPlaceEmpty`.

`semantic-small.cfg` is the exact constants-only extraction of the imported
configuration: `N = 4`, `M = 4`, and the two finite model-value assignments.
It contains no invariant, property, specification, deadlock, or transition
directive.

## Network-disabled gold result

The candidate was the exact imported source with only `MODULE Chameneos`
changed to `MODULE Solution`. Reversing that byte replacement recovers the
source exactly; its candidate SHA-256 is
`f814c969d5adc97cb6392eb744cbe120b5af41c968e7641ddce4344056b8a0e9`.

The bidirectional evaluator ran with Docker networking disabled, eight CPUs,
16 GB RAM, a 120-second limit per direction, image
`sha256:94316897529011dc60e1f94c4ee35fc59844da70c20cf7e9ead72bedf8a73ad9`,
and pinned TLA+ Tools 1.7.4 JAR
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

Both exhaustive directions passed:

- oracle behavior in candidate: 139,231 generated / 34,534 distinct states,
  TLC duration 1.099 seconds;
- candidate behavior in oracle: 139,231 generated / 34,534 distinct states,
  TLC duration 1.167 seconds.

The result was `semantic_pass: true`,
`semantic_equivalence_assessed: true`, and `official_pass: null`.

## Limitations

- This is equality of the complete declared state vector only at
  `M = 4, N = 4`; it is not an unbounded proof.
- The operator-override feature is deliberately limited to audited nullary
  operators assigned identifier-valued TLC model values. It does not accept
  arbitrary expressions, parameterized operators, or implicit mappings.
- The gold candidate is an identity control, not an agent reconstruction.
- The sidecar compares `Init` and `Next` with stuttering allowed. Imported
  invariants, theorem checking, liveness, fairness, action coverage, mutants,
  traces, and robustness scopes are outside this calibration.
- The evidence is diagnostic and does not create an official task verdict.

