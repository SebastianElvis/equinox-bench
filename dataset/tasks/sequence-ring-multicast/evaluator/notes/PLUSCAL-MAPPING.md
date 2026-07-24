# Sequence-ring multicast PlusCal mapping

Date: 2026-07-20

The submission in
`examples/submissions/sequence-ring-multicast/pluscal/` is a genuine PlusCal
algorithm translated by the pinned TLA+ 1.7.4 toolchain. It uses four process
families so that every public action remains one translated atomic step:

| Observable action | PlusCal process action |
| --- | --- |
| `BeginWrite(writer)` | `BeginWriter(<<"begin-write", writer>>)` |
| `EndWrite(writer)` | `EndWriter(<<"end-write", writer>>)` |
| `BeginRead(reader)` | `BeginReader(<<"begin-read", reader>>)` |
| `EndRead(reader)` | `EndReader(<<"end-read", reader>>)` |

Only the two reader process families are fair. The generated `Spec` therefore
has the same per-reader weak fairness as the direct oracle, without adding
producer fairness. The generated variables are exactly the ten required
observable variables; no program-counter or auxiliary state is exposed.

At the final normalized task digest
`sha256:94a662b12996ffed7002d3f742cfcb0cd27fd071e98c49062fa564c2cf9d66e0`,
the direct oracle and translated PlusCal submission both pass all ten
evaluator gates and each explores 1,868 aggregate distinct states. The
PlusCal result was produced in the pinned networkless evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.

The translated PlusCal module SHA-256 is
`77e8297ff26d9c067b9eaa3ec41119d1267771c5595c7e11a8d7507d2a1bc646`.
