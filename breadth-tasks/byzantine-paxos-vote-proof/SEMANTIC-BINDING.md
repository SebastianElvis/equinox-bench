# Byzantine Paxos vote-proof semantic binding

The binding uses the unchanged upstream `VoteProof.cfg` configuration from the
TLA+ Examples commit recorded in `breadth-task.yaml`. The oracle is the pinned
`VoteProof` module. Its complete state vector is `<<maxBal, votes>>`, and its
configured behavior uses `Init` and `Next` through `Spec`.

The finite configuration assigns the exported nullary `Ballot` operator to the
exact upstream set `{0, 1, 2}`. `semantic-small.cfg` is only the exact constants
part of the pinned configuration. It does not change the protocol, invariants,
or finite scope.

The imported TLAPM dependency defines `OpToRel(_\prec_, S)`. The general source
inventory now recognizes this valid infix formal parameter. The evaluator does
not copy this unrelated helper into its configuration scope: that path remains
restricted to plain identifier formals.

The identity candidate changes only the outer module header from `VoteProof` to
`Solution`. TLC passed the complete bounded comparison in both directions:

| Direction | Generated states | Distinct states | Depth | TLC time |
|---|---:|---:|---:|---:|
| Oracle behavior in candidate | 325,839 | 6,962 | 14 | 7.50 s |
| Candidate behavior in oracle | 325,839 | 6,962 | 14 | 7.58 s |

The diagnostic report is `exact-source-identity.json`. Its SHA-256 is
`a48b7928efb3410f88886eee5e40c0015e14c310abf8af062b4e1813f1336196`.
This is exact bounded identity evidence. It is not an official model score and
does not prove unbounded equivalence.

Sources:

- [VoteProof.tla](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.tla)
- [VoteProof.cfg](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/VoteProof.cfg)
- [WellFoundedInduction.tla](https://github.com/tlaplus/tlapm/blob/fd3988fc4e930565e0fa118158055448673dbcd2/library/WellFoundedInduction.tla)
