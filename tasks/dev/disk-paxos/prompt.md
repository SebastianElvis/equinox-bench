# Disk-backed consensus with crash recovery

Write an executable TLA+ or PlusCal specification of the following one-decree
disk-backed consensus protocol.

## Model

There are exactly two processors and a finite nonempty set of disks. On every
disk, each processor owns one single-writer persistent block; all processors
may read every block. A block contains a current ballot (`mbal`), the ballot in
which its owner last entered phase two (`bal`), and that ballot's value
(`inp`). Block reads and whole-block writes are atomic. Disks may become
inaccessible to individual processors but never corrupt stored blocks.

Positive ballots are partitioned between the two processors: odd ballots
belong to `FirstProc`, even ballots to `SecondProc`. Every two members of
`Quorum` intersect. Use intersection—not union—for this assumption.

## State and recovery

The observable representation is exact. Define the public type aliases
`Phase == {"recovery", "phase1", "phase2", "done", "crashed"}` and
`MaybeValue == Value \cup {None}`. Every `phase[p]` uses exactly one of those
five quoted strings, with the stated spelling and capitalization.
`localAcceptedValue`, every persistent `acceptedValue[d][p]`, and `decision`
range over `MaybeValue`; `None` is the distinguished constant for absence,
not the string `"None"`.

Initially disk blocks contain zero, zero, and `None`; processors start in
recovery. During recovery, a processor reads its own block on every disk in
one quorum. It copies the value belonging to the maximum accepted ballot
(`bal`) among those blocks, then chooses a fresh owned ballot greater than
every `mbal` it read and enters phase one. This deliberately follows the
paper's precise appendix rule; an informal paragraph instead says maximum
`mbal`.

A failure erases the processor's volatile ballot, adopted value, progress,
and current output, and may give it a new input. Persistent disk blocks are
unchanged. Recovery is mandatory after restart. `inputHistory` and
`chosenHistory` are ghost variables: record every input ever supplied and
every output ever produced, because agreement and validity are historical
even though failure erases current output.

## Ballot phases

In phase one or two, `WriteBlock(p,d)` atomically replaces `p`'s own block on
`d` with all three fields of its local block. Only after that write may `p`
read other owners' blocks on `d`. A lower `mbal` is recorded. A non-lower
`mbal` forces a restart at a fresh owned ballot above both numbers. A
voluntary `StartBallot` is also allowed in phases one and two; it returns to
phase one and clears current phase progress while retaining `bal` and `inp`.

A phase finishes only when one same quorum consists of disks on each of which
the processor both wrote its own block and then read every other owner's
block. Separate write and read quorums may not be combined.

At the end of phase one, use the value attached to the maximum nonzero `bal`
seen across the completed disks (including the processor's local block).
If none exists, use the processor's current input. Set local `bal` to local
`mbal`, retain the selected value, enter phase two, and clear progress. At the
end of phase two, output that value and record it in `chosenHistory`.

## Properties and progress

`Safety` checks types, historical agreement, historical input validity,
ballot ownership, block consistency, and `mbal >= bal`. `Spec` is
stuttering-closed and weakly fair for each individual protocol action
instance. The paper's formal model proves safety only; do not claim
unconditional asynchronous termination. `Liveness` only requires that an
already completed phase two cannot remain pending while its phase-end action
is continuously enabled. Hidden tests separately exercise the source's
informal stable-leader condition: one nonfaulty processor continues stepping,
can access a quorum, competitors stop writing, and fresh ballots remain.

## Observable interface and deliverables

Keep every variable, action signature, and required operator named in
`task.yaml`. Auxiliary variables and helpers are allowed and projected away.
Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and optional helper
modules. Direct TLA+ and PlusCal are both supported.
