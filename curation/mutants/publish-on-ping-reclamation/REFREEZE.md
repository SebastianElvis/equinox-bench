# Publish-on-ping reclamation final evidence

## Frozen contract

- Task: `publish-on-ping-reclamation`
- Final task digest:
  `sha256:b41f95fa681be8e4d41a002e1c7c495dc8ccfe4fd43c3cc827aab60c72ad8ffe`
- Source: Singh and Brown, PPoPP 2025,
  https://doi.org/10.1145/3710848.3710890
- Archival artifact: https://doi.org/10.5281/zenodo.14219155
- Evaluator image:
  `tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`

No runtime cache, TLC state directory, PlusCal backup, or translator scratch
file is present below the task or submission roots. Such files therefore do
not contribute to the frozen digest.

## Contract audits

- Static task validation with private evidence: passed.
- Exact observable-contract lint: passed.
- Hidden evaluator API audit: passed for 19 configurations and `Check.tla`.
- Positive traces: 20/20 machine replayed.
- Negative traces: 20/20 machine rejected.
- Fairness/lasso cases: five, comprising the fair case and four distinguishing
  unfair or missing-fairness cases.

## Mutant audit

All 12 concrete source mutants were evaluated serially against the same
pre-audit task digest
`sha256:ed575d44be61a4eb26851d6be92bd00337128a6913e9b3c4e04f54b3639e34ea`.
Every mutant was killed, no check timed out, and every mutant passed the
package/build gate after the final foreign-ownership mutant was made
self-contained. The recorded kill rate is 1.0.

Binding the trace and mutant audit evidence, then setting the valid `audited`
curator status, produced the final task digest above.

## Golden submissions

| Mode | Submission digest | Local | Pinned Docker | TLC distinct states |
|---|---|---:|---:|---:|
| Direct TLA+ | `sha256:3657c3c086ef9a71385cf16c548b8109af2acb44531c32011a345b1cc1604b8d` | 10/10 gates | 10/10 gates | 7,720 |
| Genuine PlusCal | `sha256:a0193ef4acd8e39a8b459865b390d3fe57f70a4a45d34919ad84f040f03f4255` | 10/10 gates | 10/10 gates | 7,720 |

The PlusCal algorithm generates the authoritative `Init`, `Next`, and `Spec`;
the required parameterized actions are transparent projections documented in
`SEMANTIC-MAPPING.json`. Direct and PlusCal results have exact metric parity
locally and in the pinned networkless container.

## Remaining human review

- Independent source/model review by a second curator.
- Adjudicator signoff.
- Blind reconstruction.
- Private-prompt lexical leakage audit before scored-set release.
