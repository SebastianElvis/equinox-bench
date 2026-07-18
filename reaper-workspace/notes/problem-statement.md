# Problem Statement

## Research Goal

Evaluate whether a fixed-budget AI agent can translate a self-contained
natural-language description of a concurrent or distributed protocol into a
behaviorally faithful, executable TLA+ specification.

## Benchmark Model Assumptions

The benchmark is heterogeneous, so each task must instantiate every field
below explicitly in its natural-language input and hidden oracle:

- **Participants:** a finite parameterized set of processes, clients, servers,
  replicas, threads, or transactions.
- **Communication:** shared memory, authenticated point-to-point messages,
  broadcast, or an explicitly stated combination; delivery reliability and
  duplication/reordering behavior must be stated.
- **Timing:** synchronous with a stated bound, partially synchronous with an
  eventual bound, or asynchronous with no timing bound.
- **Fault timing:** static, adaptive, or mobile, as stated by the task.
- **Fault power:** none, crash-stop, crash-recovery, omission, or Byzantine.
- **Fault threshold:** an explicit expression such as `f < n/3`; tasks may ask
  the model to encode a parameter constraint but may not leave it implicit.
- **Setup/trust:** plain model, authenticated identities/PKI, shared keys,
  signatures, failure detectors, quorum assumptions, or trusted setup.
- **Scheduling:** interleaving semantics with task-specific weak/strong
  fairness assumptions.
- **Composition:** standalone protocol, layered protocol, or refinement between
  abstract and concrete machines.
- **Abstraction boundary:** the state and events the generated TLA+ model must
  expose; cryptographic primitives may be represented symbolically when the
  task states that abstraction.

## Properties Under Evaluation

1. **Trace inclusion:** every hidden intended finite behavior, projected onto
   the declared observable events, is admitted by the submitted specification.
2. **Trace exclusion:** every hidden forbidden or protocol-mutant behavior is
   rejected by the submitted specification.
3. **Safety:** for every reachable state in the bounded task configuration, the
   task-specific safety predicate holds.
4. **Progress:** under the task's declared fairness and environment assumptions,
   the task-specific temporal progress predicate holds; adversarial lasso traces
   violating those assumptions must not be incorrectly accepted as fair runs.
5. **Non-vacuity:** `Init` has a reachable state, `Next` has reachable
   non-stuttering actions, all required protocol phases/actions are reachable,
   and safety does not pass merely because relevant behavior is absent.
6. **Robustness:** the semantic verdict is preserved under allowed renaming,
   paraphrase, participant permutation, and finite-scope changes.

## Evaluation Metrics

- **Primary:** binary all-gates task success at pass@1.
- **Secondary:** syntax/load success, action coverage, positive-trace recall,
  negative-trace rejection, safety-mutant kill rate, liveness/fairness score,
  and robustness score.
- **Agent budget:** fixed wall-clock, token, and tool-call limits; SANY/TLC
  interaction is allowed and trajectories are retained.
- **Calibration:** best frontier-agent pass@1 should be approximately 25–30%
  on a private pilot and remain below 40% on the release set.

## Impossibility-Aware Construction

Task writers must not demand impossible progress guarantees. In particular,
asynchronous deterministic consensus with one crash fault must not require
unconditional termination; partially synchronous Byzantine tasks must respect
their stated resilience assumptions. Such tasks should test whether the agent
correctly represents the necessary randomization, failure detector, synchrony,
fairness, or threshold assumption rather than silently assuming it away.
