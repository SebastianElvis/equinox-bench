# Independent worker cycle: source and rights audit

## Formalism reference

- Leslie Lamport, *Specifying Systems: The TLA+ Language and Tools for Hardware
  and Software Engineers*, Addison-Wesley, 2002:
  <https://lamport.azurewebsites.net/tla/book.html>.

The book is the direct reference for the benchmark's use of TLA+ state-machine
specifications, stuttering steps, temporal properties, and weak fairness. It is
not the provenance of the particular three-state worker cycle.

## Algorithm provenance

This task is newly authored benchmark material. It is not a reconstruction,
abstraction, or transcription of a named paper, research protocol, or public
TLA+ artifact. Its three transitions are deliberately elementary:
`"idle"` to `"ready"`, `"ready"` to `"done"`, and `"done"` to `"idle"`.

The task therefore belongs in the expert-designed calibration portion of the
development set. It must not be counted toward artifact-backed or paper-derived
dataset quotas.

## Why selected

The task isolates basic benchmark mechanics from protocol difficulty. It
checks exact public enum construction, parameterized actions, independent
interleavings, cyclic rather than terminating behavior, stuttering closure,
weak fairness, and a leads-to property. A frontier agent should solve it
reliably; failures are useful evidence of packaging, syntax, or temporal
formalization problems.

## Semantic audit

- `Proc` is finite and nonempty in every evaluator configuration.
- `phase` is the only observable variable and uses exactly the quoted strings
  `"idle"`, `"ready"`, and `"done"`.
- Each action changes one worker and preserves every other worker.
- Reset returns a worker to `"idle"` so the lifecycle repeats indefinitely.
- Weak fairness applies separately to every worker's `Start`, `Finish`, and
  `Reset` actions.
- The public liveness claim is ready-to-done progress. A hidden diagnostic also
  checks done-to-idle progress so reset fairness is non-vacuous.

## Rights

The prompt, rationale, oracle, PlusCal implementation, witnesses, mutants, and
curation evidence are newly authored. Prompt prose is CC BY 4.0; oracle and
evaluator-facing code are Apache-2.0. The linked book remains under its own
copyright and is cited rather than copied.

## Disposition

Selected for the public development split as an anchor. Networkless Docker
verification is complete; independent expert review remains pending.
