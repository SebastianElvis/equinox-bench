# Natural-language formalization task

## Model

Model reliable broadcast among a finite nonempty set `CN` of correct nodes and
a finite set `FN` of faulty nodes. The sets are disjoint. Let `O1` be all
nodes, `O9` its size, and `O3` the number of faulty nodes. Require `O9` to be
greater than three times `O3`. `Value` is a nonempty set of values.

Define four quorum families over `O1`. `O11` contains sets of size `O3+1`.
`O12` contains sets of size `2*O3+1`. `O13` contains sets of size `O9-O3`.
`O14` contains sets of size `floor((O9+O3)/2)+1`.

## State

Use the exact variables `V1`, `V2`, `V5`, `V4`, and `V3`.
The broadcaster `V1` is any node. If it is correct, `V2` is in
`Value`. If it is faulty, `V2` is the distinguished value `O10`,
which is outside `Value`.

`V5` maps every correct node to a Boolean. `V4` maps every correct
node to either a value or `O10`. `V3` is a set of message records. Each
message has a type in `PROPOSE`, `ECHO`, or `READY`, a source in `O1`, and a
value in `Value`. Each message is a record with exactly the fields `"t"`,
`"src"`, and `"v"`. The `"t"` field holds the type as one of the strings
`"PROPOSE"`, `"ECHO"`, and `"READY"`. The `"src"` field holds the source node,
and the `"v"` field holds the value.

Initially, predicates are chosen independently, every correct output is
`O10`, and `V3` contains every possible message of every type and value
from every faulty node. This initial message set models arbitrary Byzantine
messages. Do not replace it with an initially empty network.

## Communication

Messages are persistent facts in a set. Adding an existing message may
stutter. Correct nodes send at most one ECHO and at most one READY because the
corresponding actions require that no such message from the node exists.

Provide `O6(n, vs)`, `O4(n, vs)`, and
`O7(n, vs)` to test whether a matching message exists from node `n`
with a value in `vs`.

## Transitions

`A1` is enabled only when the broadcaster is correct and has not sent a
proposal. It adds its proposal for `V2`.

`A7` chooses a correct node and a Boolean. A false predicate may
stay false or become true. A true predicate must remain true. No other state
changes.

`A4(pm)` chooses a correct node. When that node's predicate is true,
the broadcaster has proposed `pm`'s value, and the node has not sent an ECHO,
the action adds its ECHO for that value.

`A3(eq)` requires `eq` to be in `O14`. It chooses a correct node and a
value such that every member of `eq` has sent an ECHO for the value. If the
chosen node has not sent READY, add its READY for that value.

`A6(rq)` is the same relay step using an `O3+1` quorum from
`O11` of READY senders.

`A5(rq)` requires a `2*O3+1` quorum from `O12` of READY senders for
one value. It chooses a correct node whose output is still `O10` and sets
that output to the value.

`Next` is the disjunction of these actions, with the same existential choices
as the source model.

## Faults

The faulty set is fixed. Faulty nodes do not execute transitions. Their full
range of possible PROPOSE, ECHO, and READY messages is already present in the
initial state. Correct nodes follow the protocol. There are no crashes,
recovery steps, message removal, or cryptographic state.

## Fairness

Allow stuttering. `Spec` applies weak fairness to `A1`,
`A7`, correct-source proposal receipt, ECHO quorums made only of
correct nodes, and both READY quorum actions when their witness quorums contain
only correct nodes. `A2` is this combined fairness formula. Do not require
fairness for Byzantine-message witnesses.

## Properties

`O17` checks the exact state types. `O2` says that any two correct
nodes that output values output the same value. `O18` says that a correct
broadcaster leads every correct node to permanently output its broadcast
value. `O16` says that if one correct node outputs a value, every correct
node eventually and permanently outputs that value.

`O15` says that two messages with the same correct
source and message type must carry the same value.
`O5(n)` says node `n` has output a value. `O8` is the set of all valid
message records.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `CN`, `FN`, `Value`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1`, `A2`, `A3(eq)`, `A4(pm)`, `A5(rq)`, `A6(rq)`, `A7`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O2`, `O3`, `O4(n, vs)`, `O5(n)`, `O6(n, vs)`, `O7(n, vs)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
