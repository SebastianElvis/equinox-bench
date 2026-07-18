# Curator guide

An allocation record is not a benchmark task. It becomes eligible only after
the source, prompt, oracle, tests, and license have been independently audited.

## Candidate admission

Record the DOI, venue, year, stable artifact URL, exact license, lineage,
assumptions, claimed properties, and degree of public TLA+ exposure. Reject a
candidate if it lacks an operational algorithm, cannot be finitely abstracted,
depends on unsupported probability or real-time semantics, lacks redistribution
rights, or cannot exhaust the small configuration within 120 seconds.

Score each of operational completeness, semantic richness, bounded
modelability, oracle evidence, and contamination resistance from 0 to 3.
Admission requires at least 12/15.

## Independent construction

1. Expert A completes `curation/templates/fact-sheet.yaml` and writes the oracle.
2. Expert B checks every initial state, transition, assumption, and property
   against the primary source.
3. Expert C adjudicates every disagreement.
4. Freeze the oracle before a different curator writes the prompt.
5. Use the prompt sections Model, State, Communication, Transitions, Faults,
   Fairness, Properties, Observable Interface, and Deliverables.
6. Do not include pseudocode, TLA+ fragments, citations, protocol names, or
   distinctive identifiers in a scored prompt.
7. Add a curator-only `RATIONALE.md` with the exact sections `Summary`,
   `Why selected`, `Key semantic discriminators`, and `Provenance`. Explain
   what the task models, what capability it contributes to the dataset, which
   near-miss semantics make it discriminating, and how its source and license
   support inclusion. This file is required by package validation and is never
   copied into the agent workspace.

## Oracle minimum

Every scored task needs three validated finite configurations, at least 20
positive traces, at least 20 negative traces, at least 12 retained
non-equivalent mutants, and machine-generated evidence that each retained
mutant is distinguished. Liveness tasks additionally need at least four
fairness/lasso cases.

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
they define themselves. They must not rely on convenient oracle helpers such
as a private variable tuple, threshold alias, or role-set alias. Audit that
boundary against a generated minimal candidate before collecting evidence:

```sh
uv run tlabench audit-evaluator-api TASK
```

After authoring `private/traces.yaml`, audit every witness against the frozen
oracle and write cryptographic result evidence back into the corpus:

```sh
uv run tlabench audit-traces TASK ORACLE \
  --output curation/mutants/TASK_ID/trace-audit.json
```

The default is one TLC process at a time. Do not raise `--jobs` on a host where
independent TLC processes contend for local liveness/RMI resources.

During curation only, `tlabench score --curation` permits an evidence corpus
whose audit flags have not yet been filled. Score each concrete mutated
submission to `RESULTS/MUTANT_ID.json`, then freeze the retained set:

```sh
uv run tlabench record-mutant-audit TASK RESULTS \
  --output curation/mutants/TASK_ID/audit.json
uv run tlabench validate-task TASK --private
```

The ordinary scorer never enables curation mode. Once the audit is recorded,
normal validation requires all trace digests and all mutant failure evidence.

## Prompt/oracle consistency

Run the golden submission through all gates, then test stutter-only,
accept-everything, omitted-fault, incorrect-threshold, stale-epoch, and
action-splitting mutants as applicable. A failed golden run is a dataset defect,
not a model failure. Record the resolution before retrying.

At least 20% of tasks must be blindly reconstructed by an expert who has not
seen the oracle. At least 90% of that sample must pass all gates.

## Leakage and release

Normalize identifiers, remove names and citations, and compare prompt n-grams
against paper text, artifact documentation, and public TLA+ corpora. Human
review remains required because a low lexical match does not prove semantic
decontamination.

Only `audited` tasks may enter a private pilot. Only `released` development
tasks may ship with public checks and oracles.
