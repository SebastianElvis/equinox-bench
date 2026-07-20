# TSO deque refreeze and PlusCal mapping

## Frozen contract

The refreeze uses task digest
`sha256:767cc7146d8e13585cf558b58154b1c99f551523ce2d5e8c6d0016ba958695b1`.
The evaluator API audit loads all 17 private configurations against a minimal
candidate and checks all 16 observable variables. The supplied `TSO` module is
used as the sole definition of slot and bottom store-buffer records.

Fresh evidence validates all 40 semantic traces (20 positive and 20 negative)
and kills all 12 retained mutants. The mutants distinguish FIFO-store order,
publication before completion, a draining pop fence, ordered thief loads, the
top CAS, last-item ownership, multi-item pop behavior, and strong flush
fairness.

The direct oracle passes all ten gates locally and in the pinned evaluator
image. Both runs explore 142,780 aggregate distinct TLC states. The isolated
property controls are independent: replacing `Safety` with `FALSE` fails only
the safety gate, while replacing `Liveness` with `FALSE` fails only the
liveness gate.

## Genuine PlusCal mapping

The genuine PlusCal submission is
`examples/submissions/tso-fenced-owner-thief-deque/pluscal`. Its generated TLA+
exposes the exact required action signatures without handwritten
post-translation wrappers:

- one looping process per item generates `BeginPush(v)`;
- tagged singleton push and pop processes generate the zero-argument owner
  actions;
- one looping process per thief generates the parameterized steal actions;
- one strongly fair process per participant generates `Flush(p)`.

Each weak-memory boundary remains a separate PlusCal label. In particular, the
slot store, bottom publication, FIFO flush, pop decrement, draining fence,
ordered top/bottom/item loads, and CAS claim are never coalesced. Tagged owner
process identifiers keep the owner control programs disjoint from the
untagged participant identifiers used by `Flush(p)`.

The first translated prototype exposed two useful parity hazards which the
final source repairs:

1. loop-entry labels introduced projected stuttering between required action
   labels, so each process now loops with explicit `goto` edges between the
   required labels; and
2. sequential PlusCal assignment made `memBottom := memTop + 1` observe the
   just-incremented top, so the last-item owner claim now assigns both indices
   from the saved pre-state value `t`.

The final translated submission passes all ten gates locally and in the pinned
evaluator image, exploring 142,591 aggregate distinct TLC states in each run.
It admits all 22 scored positive checks, rejects all 21 negative checks, and
passes all eight liveness checks. The direct and PlusCal state totals differ
only because the generated program counters are auxiliary state; projected
behavior passes both refinement directions.

Evaluator image:
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
