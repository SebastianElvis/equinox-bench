# Unordered-cut snapshot PlusCal semantic mapping

## Status

The package at
`examples/submissions/unordered-cut-snapshot/pluscal/` is a genuinely authored
and translated PlusCal model. The pinned translator generated the TLA+ block
from the algorithm comment. It is not the direct oracle relabelled as
PlusCal.

The translated package and direct oracle pass all ten evaluator gate families
locally and in the pinned networkless Docker image at task digest
`sha256:7d977b07cccd2286918f9f436b596c85362610ad1e869ebc8730874a28c062d5`.
Both explore 31,700 aggregate distinct states.

## Observable state

The PlusCal algorithm declares exactly the ten observable variables:
`app`, `sentSeq`, `network`, `phase`, `localSnap`, `postRecord`, `cutKnown`,
`cut`, `channelSnap`, and `markers`. There is no generated program-counter
variable because every looping process has a single label. Consequently every
loop body translates to one atomic TLA+ action.

## Exact action mapping

| Required action | Generated process action | Tagged process identifier | Atomic effect |
|---|---|---|---|
| `Send(p,q,v)` | `Sender` | `<<"send",p,q,v>>` | Assign the next per-link sequence and insert the message. |
| `Deliver(p,q,s)` | `ApplicationDeliverer` | `<<"deliver",p,q,s>>` | Remove one matching message, increment the receiver, and update post-record/cut classification together. |
| `StartSnapshot(r)` | `Starter` | `<<"start",r>>` | Freeze local state and every outgoing cut, then emit markers. |
| `DeliverCut(p,q)` | `CutDeliverer` | `<<"cut",p,q>>` | Consume the marker, optionally record the receiver, propagate markers, and classify the received prefix together. |
| `FinishSnapshot(p)` | `Finisher` | `<<"finish",p>>` | Move a recorded process to done after every known prefix has drained. |

Each public wrapper adds only domain guards and invokes one generated process
action. It does not merge actions, split a transition, or introduce projected
intermediate states. Application delivery, cut delivery, and finish processes
are declared fair, reproducing the direct model's weak-fairness boundary.

## Verification

The evaluator image was
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
Direct and PlusCal packages both:

- admit all 20 positive traces and reject all 20 negative traces;
- reach all five required actions and both task-specific phases;
- pass both refinement directions;
- pass the hidden and candidate safety checks;
- pass all seven liveness/fairness checks; and
- pass both robustness configurations.

The direct submission digest is
`sha256:dfce44e2b35c6c0ae9e4859a1dcbf650d967f3a57c2a53e75d263e91453af544`.
The PlusCal submission digest is
`sha256:dbd1ae5eb494c50db24f3b5e4dbe3db72aa4574d3add23e70d96cf212f743639`.

