# Semantic Breadth Evaluator Prototype

## Purpose

The prototype checks bounded behavioral faithfulness between an imported TLA+
oracle and a candidate `Solution.tla`. It does not compare source text and does
not treat successful parsing or TLC execution as semantic correctness.

The evaluator consumes a prompt-ready breadth package, a candidate directory, a
machine-readable observable contract, and one finite TLC configuration. The
contract identifies both modules, their shared constants, the complete state
variable vector, and the `Init` and `Next` operators.

## Semantic check

For modules \(A\) and \(B\), the evaluator generates a wrapper whose variables
are the contract state vector plus a sticky violation bit. It explores
\(A\)'s reachable states. An initial state violates the check when it satisfies
\(A.Init\) but not \(B.Init\). A transition violates the check when it satisfies
\(A.Next\) but not \(B.Next\) under the identical current and next state.
Stuttering is added to both sides by default.

The evaluator runs this construction in both directions:

1. oracle behavior must be admitted by the candidate;
2. candidate behavior must be admitted by the oracle.

Thus, within the finite TLC scope, a semantic pass establishes equality of the
two modules' initial states and transition relation over the declared state
vector. TLC invariant counterexamples are classified as semantic mismatches;
parse failures, unexpected TLC failures, and timeouts remain infrastructure
outcomes rather than false semantic verdicts.

Example contract:

```yaml
schema_version: "1.0"
oracle_module: Protocol
candidate_module: Solution
constants: [Node]
variables: [messages, state]
init_operator: Init
next_operator: Next
oracle_state_constraint: StateConstraint
candidate_state_constraint: StateConstraint
allow_stuttering: true
```

Only `CONSTANT`/`CONSTANTS` blocks are inherited from the supplied finite
configuration. Optional constraint names are explicitly re-exported through
the generated wrapper.

## Result honesty

`semantic_pass` is Boolean only when both TLC runs completed as semantic
comparisons. It is `null` on infrastructure failure. `official_pass` is always
`null`: the prototype does not implement the benchmark's other mandatory
gates.

## Current limitations

- The contract variables must be the complete state vector of both modules.
  Candidate auxiliary variables and existential projection are not yet
  supported.
- The check is finite and safety-oriented. It does not establish unbounded
  refinement.
- Liveness, fairness, hidden properties, required-action coverage, mutants,
  robustness scopes, and multi-configuration aggregation are not included.
- Oracle and candidate currently need matching constant and state-variable
  names as declared by the contract.
