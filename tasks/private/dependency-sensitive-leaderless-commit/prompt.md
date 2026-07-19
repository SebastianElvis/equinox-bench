# Dependency-sensitive leaderless commit

## Model

`Node` and `Command` are finite, nonempty sets. Each node owns one logical
instance, so an instance is identified by its owner. `Down` is the fixed set of
unresponsive replicas. Down replicas neither start instances nor send replies.
The responsive replicas must contain a strict majority.

`NoCommand` is a model value outside `Command` and is the required sentinel.
`AllDistinctConflict` says whether every pair of distinct commands interferes.
Equal commands never interfere. `MaxActive` bounds how many owner instances may
leave the idle phase in the model. `MaxBallot` bounds recovery ballots.

A slow quorum is any responsive set of at least floor(|Node|/2)+1 replicas. A
fast quorum for owner `p` is a responsive set containing `p` whose size is at
least floor(|Node|/2)+floor((floor(|Node|/2)+1)/2).

Use these exact public type aliases:

```tla
Status == {"idle", "preaccepted", "accepted", "committed"}
Phase == Status \cup {"preparing"}
MaybeCommand == Command \cup {NoCommand}
```

All phase values are the exact quoted TLA+ strings shown above. `NoCommand` is
the supplied model-value sentinel, not a quoted string.

## State

Expose exactly these observable variables. You may add auxiliary state.

- `phase \in [Node -> Phase]`; `phase[p]` is `"idle"`, `"preaccepted"`,
  `"accepted"`, `"committed"`, or `"preparing"`.
- `command \in [Node -> MaybeCommand]`; `command[p]` is the command in
  instance `p`, or the sentinel outside `Command`.
- `known[r]` is the set of owner instances observed by replica `r`.
- `preDeps[p][r]` and `preSeq[p][r]` are replica `r`'s dependency and sequence
  replies for instance `p`.
- `seq[p]` is the selected sequence number for instance `p`.
- `acceptedBy[p]` is the set of replicas that accepted its current attributes.
- `decided \in [Node -> MaybeCommand]`; `decided[p]` is its decided command or
  the sentinel.
- `learned \in [Node -> [Node -> MaybeCommand]]`; `learned[r][p]` is the
  decision for `p` learned by `r`, or the sentinel.
- `ballot[p]`, `coordinator[p]`, `savedPhase[p]`, and `prepareVotes[p]` record
  the bounded prepare-based recovery state.

Initially every phase is idle, every command/decision/learned entry is the
sentinel, all sets and reply maps are empty or zero, every ballot is zero, each
owner coordinates its own instance, and each saved phase is idle.

For a command in instance `p`, its local dependencies at replica `r` are the
other instances already in `known[r]` whose non-sentinel commands interfere
with that command. The sequence selected from a dependency set is one plus the
maximum current sequence of those dependencies, with maximum of the empty set
equal to zero.

## Transitions

Expose these parameterized actions with exactly these names and signatures.

- `Submit(p,c)` is enabled only for responsive `p`, command `c`, and idle
  instance `p`. It stores `c`, enters preaccepted, makes `p` know its own
  instance, and records the locally computed dependency set and sequence as
  `p`'s own reply.
- `ReceivePreAccept(r,p)` is enabled for a responsive replica that has not
  observed preaccepted instance `p`. It observes `p`; its dependency reply is
  the union of the owner's initial dependencies and its locally known
  interfering instances. Its sequence reply is the maximum of the owner's
  initial sequence and one plus every dependency's current sequence.
- `FastCommit(p)` requires a fast quorum that observed `p` and whose dependency
  and sequence replies exactly match the owner's initial attributes. It enters
  committed, decides the command, and lets the owner learn it.
- `EnterSlow(p)` requires a slow quorum that observed preaccepted `p`. It unions
  that quorum's dependency replies, takes their maximum sequence reply, enters
  accepted, and records the current coordinator as the first acceptor. This
  action remains permitted even when a fast commit was possible.
- `ReceiveAccept(r,p)` lets a responsive replica not already in
  `acceptedBy[p]` accept an accepted instance and observe it.
- `SlowCommit(p)` requires an accepted instance whose acceptors contain a slow
  quorum. It commits, decides the stored command, and lets the owner learn it.
- `Learn(r,p)` lets a responsive replica with no learned value for `p` learn
  the exact decision of a committed instance.
- `StartRecovery(r,p)` lets responsive `r`, different from the current
  coordinator, start recovery of a preaccepted or accepted instance when its
  ballot is below `MaxBallot`. It saves the old phase, increments the ballot,
  enters preparing, changes coordinator to `r`, counts `r`'s prepare reply,
  and refreshes `r`'s dependency and sequence reply from its local knowledge.
- `ReplyPrepare(r,p)` lets another responsive replica contribute once to a
  preparing instance, observe it, and refresh its dependency and sequence
  reply by the same rule.
- `FinishRecovery(p)` requires prepare replies containing a slow quorum. It
  unions that quorum's dependency replies, takes their maximum sequence reply,
  clears prepare replies, resumes at accepted, and counts the recovery
  coordinator as the first acceptor.

No other transition changes observable state.

## Faults

`Down` models crash-stop or indefinitely unavailable replicas. They cannot
submit, coordinate progress, receive either phase, learn, or contribute
prepare replies. No Byzantine fabrication, message loss state, or dynamic
recovery is in this task. Progress is required only because a responsive
majority exists.

## Fairness

Use weak fairness for every responsive source/destination instance of
pre-accept receipt, phase-two acceptance, decision learning, and prepare reply.
Use weak fairness for each responsive instance's disjunction of fast commit
and slow entry, and separately for slow commit and recovery completion.
Recovery start itself is nondeterministic and is not required to occur.

## Properties

`TypeOK` must type every observable. `Safety` must at least ensure:

- a decision is a committed instance's stored command;
- every learned value equals the corresponding decision; and
- any two committed interfering commands are ordered by at least one of the
  two instances naming the other as a selected dependency.

`Liveness` says every responsive instance that leaves idle eventually decides.
The hidden evaluator also requires every responsive replica eventually to
learn every decision.

`StateConstraint` bounds the number of non-idle instances by `MaxActive`. In
the three-active distinguishing scope, it retains only idle and preaccepted
states; this keeps exhaustive enumeration finite while preserving all
three-instance pre-accept reply interactions.

## Observable interface and deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. The module must
be named `Solution` and define `Init`, `Next`, `Spec`, `TypeOK`, `Safety`,
`Liveness`, `StateConstraint`, and all ten actions above. Auxiliary variables,
operators, and local modules are allowed, but the observable names, action
signatures, phase labels, and sentinel behavior must remain exact.
