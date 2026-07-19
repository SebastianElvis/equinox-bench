# Byzantine Paxos source audit

## Sources

The primary algorithm source is Leslie Lamport’s DISC 2011 paper,
[Byzantizing Paxos by Refinement](https://doi.org/10.1007/978-3-642-24100-0_22),
and its [BPCon project page](https://lamport.azurewebsites.net/tla/byzpaxos.html).
The machine-readable artifact is `BPConProof.tla` from the
[TLA+ Examples repository](https://github.com/tlaplus/Examples/tree/master/specifications/byzpaxos),
pinned at commit `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.
The paper describes BPCon as an abstraction and generalization of the core of
Castro and Liskov’s [Practical Byzantine Fault
Tolerance](https://www.usenix.org/conference/osdi-99/presentation/practical-byzantine-fault-tolerance).

## License boundary

The pinned TLA+ Examples repository is MIT licensed; the local license copy is
`docs/related-work/2019-tlaplus-examples-byzpaxos.MIT.LICENSE.md`. The two
papers have no asserted open redistribution license in this repository; their
rights notes mark them for review. The benchmark prompt, oracle, witnesses,
and mutants are new Apache-2.0 benchmark material.

## Semantic audit

The benchmark preserves these BPCon decisions:

- good and Byzantine acceptors are disjoint prophecy sets;
- every pair of Byzantine quorums intersects in a good acceptor;
- each weak quorum contains a good acceptor;
- leaders may send conflicting phase-1c proposals at any time;
- faulty acceptors may fabricate any well-typed 1b, 2av, or 2b message under
  their own authenticated identity;
- a good acceptor learns only 1b messages that were actually sent;
- the safe-value test has both the “no previous vote” and carry-over cases;
- carry-over requires a Byzantine quorum of bounded prior-vote reports and a
  weak quorum carrying relay evidence for the selected value;
- a good acceptor sends at most one relay in a ballot or any earlier ballot
  after relaying in a later ballot;
- voting requires matching relays from one Byzantine quorum.

The benchmark bounds natural-number ballots and message-set cardinality only
to make exhaustive TLC finite. Message sets remain persistent and delivery
remains asynchronous.

## Liveness decision

This is deliberately a safety-only task. The source artifact’s `Spec` contains
no fairness, and the project page says assumptions on leader behavior are
needed for liveness. Adding a fairness obligation would test a new protocol,
not reconstruction of BPCon. Consequently `has_liveness` is false and no
fairness-lasso cases are claimed.

## Divergences

The original artifact learns an arbitrary subset of sent 1b messages in one
action. The benchmark exposes an equivalent single-sender learning action;
repetition constructs any subset. Uniform message records replace the
artifact’s union of record types so TLC configurations remain robust. These
are representational changes, not changes to enabling conditions.

## Observable-contract audit

Prompt version 1.1 publishes the complete representation previously implicit
in the executable model and private checker. `RelayRecord` is exactly
`[bal : Ballot, val : Value]`. `Message` is a total seven-field record with
fields `type`, `bal`, `val`, `acc`, `mbal`, `mval`, and `hist`; its exact
quoted type tags are `"1a"`, `"1b"`, `"1c"`, `"2av"`, and `"2b"`. The
manifest also publishes `Ballot == 0..MaxBallot` and
`Acceptor == Good \cup Faulty`.

This is a contract disclosure, not a semantic change: the oracle, both golden
models, and `private/Check.tla` already used precisely these domains, fields,
and tags. `tlabench lint-contract` checks all four public aliases and all six
observable variables with zero issues.

Candidate-authored `Safety` is now checked separately from the authoritative
independent `HiddenSafety` oracle. Direct and PlusCal goldens pass both
checks. A controlled `Safety == FALSE` submission leaves hidden safety and
the other nine gates intact but fails the candidate-safety check, resolving
the earlier diagnostic-quality follow-up without weakening hidden scoring.
