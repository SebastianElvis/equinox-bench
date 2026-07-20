# CCF Raft bounded semantic gold check

Date: 2026-07-21

This note records a diagnostic gold run for
`breadth-tasks/ccf-raft-model-checking`. It is not an official benchmark
score.

## What was compared

The oracle is the imported
[`MCccfraft.tla`](../../breadth-tasks/ccf-raft-model-checking/upstream/tla/consensus/MCccfraft.tla)
at Microsoft CCF commit
`ded6766afb0dbe0604f70a1e67c5ac29a158a162`. The gold `Solution.tla` was
created in `/tmp` by changing only the module header from `MCccfraft` to
`Solution`. No imported CCF transition definition was edited.

The contract compares all 15 CCF state variables in both directions. It uses
the upstream protocol `Init` and `Next` operators. The evaluator-owned
[`CCFRaftSemanticScope.tla`](../../breadth-tasks/ccf-raft-model-checking/CCFRaftSemanticScope.tla)
provides only:

- finite replacements for `Nil` and unused abstract-refinement operator
  constants; and
- a TLC state constraint for one server, term at most 2, logs of length at
  most 3, at most one configuration and queued message, and indices at most 3.

The scope therefore admits the source two-entry initial log and one additional
entry. It truncates exploration but does not copy, redefine, or replace any CCF
protocol action.

## Reproduction

The local diagnostic used the pinned TLA+ Tools 1.7.4 JAR with SHA-256
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`:

```sh
uv run tlabench evaluate-breadth-semantics \
  breadth-tasks/ccf-raft-model-checking/breadth-task.yaml \
  /tmp/ccf-gold-candidate-v2 \
  semantic-contract.yaml \
  semantic-small.cfg \
  --jar tools/tla2tools.jar \
  --timeout-seconds 120 \
  --output /tmp/ccf-semantic-gold-v2.json
```

The generated evaluator work directories were then replayed in Java 21:

```sh
docker run --rm --network none --cpus 8 --memory 16g \
  -v "$PWD/tools/tla2tools.jar:/tools/tla2tools.jar:ro" \
  -v "/tmp/ccf-docker-capture-v6/SemanticOracleToCandidate:/work" \
  -w /work eclipse-temurin:21-jre \
  java -cp /tools/tla2tools.jar tlc2.TLC \
  -cleanup -workers 1 -deadlock \
  -config SemanticOracleToCandidate.cfg SemanticOracleToCandidate

docker run --rm --network none --cpus 8 --memory 16g \
  -v "$PWD/tools/tla2tools.jar:/tools/tla2tools.jar:ro" \
  -v "/tmp/ccf-docker-capture-v6/SemanticCandidateToOracle:/work" \
  -w /work eclipse-temurin:21-jre \
  java -cp /tools/tla2tools.jar tlc2.TLC \
  -cleanup -workers 1 -deadlock \
  -config SemanticCandidateToOracle.cfg SemanticCandidateToOracle
```

Both Docker runs exhausted the model without error:

| Direction | Generated | Distinct | Depth | Result |
|---|---:|---:|---:|---|
| Oracle behavior in candidate | 14 | 4 | 3 | pass |
| Candidate behavior in oracle | 14 | 4 | 3 | pass |

## Interpretation and limitations

This establishes that the exact gold rename passes the bidirectional wrapper
under the declared finite scope. The state graph is deliberately small and is
an infrastructure/anchor check, not evidence that the task is sufficiently
difficult.

The prototype compares the complete declared state vector, not an existential
projection over candidate auxiliary state. It does not yet score action
coverage, hidden mutants, safety properties, liveness, fairness sensitivity,
or robustness across larger configurations. The false replacements for the
abstract `Extend` operator constants are safe only for this `Init`/`Next`
diagnostic because those abstraction operators are not in the explored
transition relation.
