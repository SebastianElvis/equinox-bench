# Transaction-local Byzantine recovery

Produce an executable TLA+ or PlusCal specification with module name
`Solution`. The finite model represents a set `Tx` of transactions touching
every member of the nonempty set `Shard`.

## Model

For each shard there are exactly `ReplicaCount = 5 * FaultBound + 1` replicas,
of which at most `FaultBound` may be Byzantine. `FaultBound` is positive.
`CorrectOwner` is the set of transaction owners that follow the protocol.
Owners outside that set may stop after exposing a tentative or logged decision.
Safety is asynchronous. Progress assumes an eventually synchronous interval,
a correct interested recoverer, and the fairness stated below.

Replica identities and signatures are abstracted into authenticated reply
counts. A correct replica votes once for a transaction, while a Byzantine
replica may equivocate. Consequently, at one shard each decision count is at
most `ReplicaCount`, and the sum of the commit and abort counts is at most
`ReplicaCount + FaultBound`.

`NoTx` is distinct from every member of `Tx`. At most `MaxActive`
transactions may ever leave `idle` in one bounded execution; completed
transactions still count toward this finite-scope bound.

## State

Use these exact public aliases and TLA+ set expressions:

- `Phases == {"idle", "voting", "logging", "stalled", "recovering",
  "fallback", "electing", "proposing", "certified", "complete"}`;
- `Decisions == {"none", "commit", "abort"}`;
- `Routes == {"none", "fast", "slow", "fallback"}`; and
- `RealDecisions == {"commit", "abort"}`.

The required observable variables have these exact types:

- `phase \in [Tx -> Phases]`;
- `commitVotes`, `abortVotes \in
  [Tx -> [Shard -> 0..ReplicaCount]]`;
- `decision`, `certificate`, `proposal \in [Tx -> Decisions]`;
- `route \in [Tx -> Routes]`;
- `loggedCommit`, `loggedAbort \in [Tx -> 0..ReplicaCount]`;
- `recoverer \in [Tx -> Tx \cup {NoTx}]`;
- `recoveryReplies`, `seenCommit`, `seenAbort`, `electionVotes`, and
  `adoptions` are in `[Tx -> 0..(ReplicaCount - FaultBound)]`;
- `view \in [Tx -> 0..MaxView]`;
- `leaderCorrect \in [Tx -> BOOLEAN]`;
- `writtenBack \in [Tx -> SUBSET Shard]`; and
- `completed \in Seq(Tx)`.

Duplicate-freedom of `completed` is a safety invariant, not part of its
representation type.

Initially every transaction is `idle`; all counts and views are zero; decisions,
routes, certificates, and proposals are `none`; recoverers are `NoTx`; Boolean
leader flags are false; writeback sets and the completion sequence are empty.

The allowed phase strings are `idle`, `voting`, `logging`, `stalled`,
`recovering`, `fallback`, `electing`, `proposing`, `certified`, and `complete`.
Decision strings are `none`, `commit`, and `abort`. Route strings are `none`,
`fast`, `slow`, and `fallback`.

## Thresholds

Use these exact thresholds:

- a fast commit requires all `ReplicaCount` commit replies at every shard;
- a slow commit is available with at least `3 * FaultBound + 1` commit replies
  at every shard;
- a fast abort is available when some shard has at least
  `3 * FaultBound + 1` abort replies;
- a slow abort is available when some shard has at least
  `FaultBound + 1` abort replies;
- a durable logging or recovery certificate needs
  `ReplicaCount - FaultBound` matching replies;
- fallback leadership needs `ReplicaCount - FaultBound` matching election
  messages.

## Transitions

`StartTransaction(t)` changes an idle transaction to `voting` if the active
bound permits it.

`CollectVote(t,s,d)` adds one authenticated `commit` or `abort` reply while
the transaction is voting, respecting the equivocation bound above.

`SelectDecision(t,d)` may select `commit` only when every shard has a slow
commit quorum, or select `abort` only when some shard has a slow abort quorum.
A fast commit uses route `fast` exactly when every shard has its fast commit
threshold. A fast abort uses route `fast` exactly when some shard has its fast
abort threshold. Other eligible selections use route `slow`. Fast selections
enter `certified`; slow selections enter `logging`.

`LogDecision(t,d)` records one matching logging-shard reply for the selected
slow decision. The two logged counts obey the same Byzantine equivocation
bound as vote counts. A faulty owner may additionally expose replies for the
opposite decision, but only if that opposite decision is itself justified by
the prepare thresholds.

`FormCertificate(t,d)` records decision `d` as the certificate. It is enabled
for a fast selected decision, or once at least `ReplicaCount - FaultBound`
logging replicas match `d`. It must never replace an existing certificate.

`StallOwner(t)` moves an unfinished transaction with a selected decision and
no installed recoverer to `stalled`. This represents the original owner
stopping before recovery begins; existing votes, logs, and certificates
remain.

`StartRecovery(h,t)` requires `h` in `CorrectOwner`, a distinct faulty-owned
target `t` in `logging` or `stalled`, no current recoverer, and at least
`ReplicaCount - FaultBound` logged replies in total. It installs `h`, clears
recovery reply counts, and enters `recovering`.

`CollectRecoveryReply(h,t,d)` collects one authenticated reply for a logged
`commit` or `abort` decision. It requires that `h` is the installed recoverer,
that a corresponding logged reply exists that has not yet been represented,
and that the total recovery replies do not exceed
`ReplicaCount - FaultBound`.

`ResumeConsistent(h,t,d)` is available after
`ReplicaCount - FaultBound` recovery replies when all report the same
decision. It restores that decision. If a matching certificate already
exists, enter `certified`; otherwise enter `logging` and continue durability.

`InvokeFallback(h,t)` is available after recovery has observed at least one
reply for each decision. It enters the transaction-local fallback protocol
without changing earlier evidence.

`AdvanceView(h,t)` requires the installed recoverer, a fallback or proposing
phase, and room below `MaxView`. It increments the transaction's view, clears
the election, proposal, adoption count, and leader flag, and enters
`electing`.

`CollectElection(t)` adds one matching election message while electing, up to
`ReplicaCount - FaultBound`.

`InstallLeader(t,good)` requires a full election quorum. It records whether
the deterministic leader for this view is correct and enters `proposing`.

`ProposeFallback(t,d)` chooses the reconciled decision. If a certificate
already exists, only that decision is valid. Otherwise choose the strict
majority among logged commit and abort replies; on a tie choose `abort`.
A correct or faulty installed leader is constrained by this validity rule,
and may publish at most one proposal in a view.

`AdoptFallback(t,d)` adds one adoption of the current proposal, up to
`ReplicaCount - FaultBound`.

`CertifyFallback(t,d)` requires a full adoption quorum, installs the
certificate and decision, sets route `fallback`, and enters `certified`.

`WriteBack(t,s)` adds a previously missing shard to `writtenBack[t]` only for
a certified transaction. `CompleteTransaction(t)` requires every shard to
have received writeback, moves the transaction to `complete`, and appends it
once to `completed`.

## Fairness and properties

`TypeOK` checks all declared types, distinguished constants, quorum arithmetic,
the active bound, count bounds, and duplicate freedom of `completed`.
`Safety` must imply `TypeOK`, prevent conflicting certificates, require every
certificate to equal the transaction decision, preserve certified fallback
validity, and require completed transactions to have written back their
certificate to every shard.

`Spec` is `Init /\ [][Next]_vars` plus weak fairness, per active transaction,
for vote collection and decision selection; slow logging and certification;
starting and advancing recovery; collecting recovery replies and choosing
consistent or divergent recovery; election, proposal, adoption, and fallback
certification; and writeback and completion. A weakly fair union may be used
where alternatives are mutually exclusive. `Liveness` says every transaction
that leaves `idle` eventually reaches `complete`.

The evaluator executes candidate-authored `Safety` and `Liveness` directly as
diagnostic properties. Independent hidden safety and progress properties
remain authoritative.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. Auxiliary local
modules are permitted. Do not rename or omit required observable variables,
actions, or operators.
