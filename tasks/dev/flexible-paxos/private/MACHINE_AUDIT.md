# Machine audit

The benchmark evaluator has exhaustively checked the direct oracle and the
independently translated PlusCal golden against all ten mandatory gate
families.

Evidence retained in the repository:

- `private/traces.yaml`: 24 positive and 24 negative witnesses, each carrying
  an audit-result digest;
- `curation/mutants/flexible-paxos/trace-audit.json`: 48/48 machine-validated
  trace replays;
- `private/mutants.yaml`: 13 SANY-clean, non-equivalent mutants with distinct
  failed-gate evidence;
- `curation/mutants/flexible-paxos/audit.json`: 13/13 retained mutants killed;
- `curation/mutants/flexible-paxos/golden-score.json`: direct-TLA+ result;
- `curation/mutants/flexible-paxos/pluscal-score.json`: translated PlusCal
  result; and
- `curation/mutants/flexible-paxos/golden-docker-score.json`: isolated
  networkless evaluator result.

The hidden evaluator API audit parses `Check.tla` against a generated stub
containing only declared constants, variables, actions, and required
operators. No candidate helper is referenced.

The supplied small scope permits internally disjoint phase-one quorums; the
medium scope permits internally disjoint phase-two quorums. Both retain the
cross-family intersection axiom. The edge scope verifies singleton behavior.

This is a machine audit, not independent expert approval. Source-to-oracle
review, blind reconstruction, and release signoff remain pending.
