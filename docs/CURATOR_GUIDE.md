# Curator guide

Create a task package as soon as you start work. Record incomplete suitability
checks as `unknown` in `task.yaml`. Do not keep a separate candidate registry.

## Source review

Record the DOI, venue, year, stable artifact URL, exact license, lineage,
assumptions, claimed properties, and degree of public TLA+ exposure. Record
`not_satisfied` when records show a suitability defect. Record `unknown`
when the source lacks sufficient records. Keep the reason in the generated
property observation.

Record the result of each suitability check in the five dataset properties.
Experiments select tasks with direct property filters. The project does not
use one admission score or one qualified state.

## Independent construction

1. Expert A creates `dataset/tasks/<task>/task.yaml` and writes the golden spec.
2. Expert B checks every initial state, transition, assumption, and property
   against the primary source.
3. Expert C adjudicates every disagreement.
4. Freeze the golden spec before a different curator writes the prompt.
5. Use the prompt sections Model, State, Communication, Transitions, Faults,
   Fairness, Properties, Observable Interface, and Deliverables.
6. Do not include pseudocode, TLA+ fragments, citations, protocol names, or
   distinctive identifiers in a scored prompt.
7. Add a curator-only `RATIONALE.md`. Use the exact sections `Summary`, `Why
   selected`, `Criteria`, `Records`, and `Source record`. Use the fixed bold
   labels from the template. Explain what the task models. Explain what
   capability it adds to the dataset. Describe the source-grounded criteria,
   near-miss semantics, finite scope, and abstraction assumptions. Record the
   source and license basis. Run `uv run tlacurator sync-rationales` to create
   the generated records text. Do not edit generated text between its
   markers. The file is required by package validation. The runner never
   copies it into the agent workspace.

## Evaluator records

Set `evaluator_validation` to `satisfied` only when a task has three validated
finite configurations, at least 20 positive traces, at least 20 negative
traces, at least 12 retained non-equivalent mutants, and machine-generated
records that each retained mutant is distinguished. A liveness task also
needs at least four fairness or lasso cases.

Every liveness task must also test the candidate-authored `Spec` directly.
An evaluator-defined `FairSpec` is useful for controlled positive and negative
lassos, but it does not prove that the submission declared the required
fairness. Add hidden checks with `SPECIFICATION Spec` for both the required
progress property and a `HiddenRequiredFairness` formula built from the
candidate's exposed actions. Retain an omitted-fairness mutant that fails this
candidate-level check. When weak rather than strong fairness is semantically
required, add a bounded behavior admitted by weak fairness but excluded by
blanket strong fairness; if no such discriminator finishes within task limits,
record that evaluator gap instead of claiming exact fairness equivalence.

Use reachability checks for positive witnesses: define a hidden predicate that
recognizes completion and ask TLC to disprove its negation. Use invariants or
temporal properties for negative witnesses. Full trace constraints should use a
hidden monitor module and existentially ignore candidate auxiliary state.

Hidden modules may reference only constants, variables, actions, and required
operators in the observable API, standard or supplied modules, and operators
they define themselves. They must not rely on convenient golden spec helpers such
as a private variable tuple, threshold alias, or role-set alias. Audit that
boundary against a generated minimal candidate before collecting records:

```sh
uv run tlacurator audit-evaluator-api TASK
```

After authoring `evaluator/traces.yaml`, audit every witness against the frozen
golden spec and write cryptographic result records back into the corpus:

```sh
# TODO(curator): confirm audit-traces writes into the merged evaluator/audit.yaml
# `traces:` key before relying on this command as written.
uv run tlacurator audit-traces TASK GOLDEN \
  --output TASK/evaluator/audit.yaml
```

The default is one TLC process at a time. Do not raise `--jobs` on a host where
independent TLC processes contend for local liveness/RMI resources.

Use the analysis tools before you use the scorer. Run each concrete mutated
submission in an isolated development environment. Save its result as
`RESULTS/MUTANT_ID.json`. Then freeze the retained set:

```sh
# TODO(curator): confirm record-mutant-audit writes into the merged evaluator/audit.yaml
# `mutants:` key before relying on this command as written.
uv run tlacurator record-mutant-audit TASK RESULTS \
  --output TASK/evaluator/audit.yaml
uv run tlabench validate-task TASK --private
```

The scorer always requires complete evaluator records. It cannot change the
task package or the dataset metadata. Validation requires all trace digests
and all mutant failure records.

## Abstraction soundness audit

A finite golden spec may omit implementation detail, but it must not silently
change which histories are legal. Before you freeze a golden spec, record the
linearization point or temporal interpretation of every operation result and
every abstract-history update. Then exercise overlapping operations where a
physical reservation precedes a delayed data access, another operation
overtakes it, and one participant stops. Check both the physical state and the
abstract history at every return action.

In particular:

- do not equate occupied physical cells with logical queue contents unless the
  source proves that relationship under pending reservations;
- represent committed-but-not-yet-returned operations explicitly when they can
  justify a later empty or failure result;
- do not update an abstract FIFO only at a convenient physical action if the
  source permits a different linearization ordering;
- do not collapse several hazard, era, epoch, or reference-count slots into
  one scalar reservation when a thread may retain several protected objects;
- preserve source-distinct parent, target, helper, and handoff reservations
  whenever reclamation scans observe them separately; and
- treat environment admission guards, such as bounded capacity or a finite
  allocator, as explicit scope assumptions rather than protocol transitions.

For each such abstraction, retain at least one positive overlapping trace and
one near-miss negative trace. If the source proof relies on completing a
pending invocation in a history extension, the golden spec must carry enough
observable or hidden history to validate that completion; a cardinality-only
invariant is not sufficient to validate the completion.

## Prompt/golden spec consistency

Run the golden submission through all gates, then test stutter-only,
accept-everything, omitted-fault, incorrect-threshold, stale-epoch, and
action-splitting mutants as applicable. A failed golden run is a dataset defect,
not a model failure. Record the resolution before retrying.

At least 20% of tasks must be blindly reconstructed by an expert who has not
seen the golden spec. At least 90% of that sample must pass all gates.

## Leakage and release

Normalize identifiers, remove names and citations, and compare prompt n-grams
against paper text, artifact documentation, and public TLA+ corpora. Human
review remains required because a low lexical match does not prove semantic
decontamination.

Use `curator_status` only to track work and control publication. Use the
dataset properties to select tasks for an experiment.
