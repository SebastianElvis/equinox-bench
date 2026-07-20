# PlusCal exact-action blocker

Status: blocked before a submission package was created.

## Requirement tested

The contract requires fifteen exact action operators. In particular, it
requires both `BeginEnqueue(p, v)` and the two-parameter helper actions
`ClaimRequest(h, p)`, `HelpReserve(h, p)`, `HelpInstall(h, p)`,
`HelpRetry(h, p)`, and `HelpComplete(h, p)`.

The task-local probe puts the enqueue update under a PlusCal label named
`BeginEnqueue`, with both public parameters encoded in the process identifier:

```tla
process (Enqueuer \in {<<"enqueue", p, v>> :
                         p \in Thread, v \in Value}) {
BeginEnqueue:
  await phase[self[2]] = "idle";
  phase[self[2]] := "reserving";
}
```

The probe was translated by PlusCal 1.11 in the pinned evaluator image
`sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with networking disabled. The generated module contains:

```tla
BeginEnqueue(self) == ...
Enqueuer(self) == BeginEnqueue(self)
Next == \E self \in {<<"enqueue", p, v>> : ...} : Enqueuer(self)
```

Thus the generated action has one `self` parameter, not the required `(p, v)`
signature. A separate process set for helper/request pairs has the same
problem: each label is generated as `Action(self)`, not `Action(h, p)`.

## Why this blocks a genuine package

The conventional workaround is to rename each PlusCal label and add a
handwritten TLA+ wrapper such as:

```tla
BeginEnqueue(p, v) == PCBeginEnqueue(<<"enqueue", p, v>>)
```

That wrapper-only relabelling is precisely what the parity requirement
excludes. Naming the label itself `BeginEnqueue` cannot work because the
generated one-argument operator collides with the required two-argument
operator. A single-process algorithm instead generates zero-argument label
actions and existentially chooses local parameters, so it also cannot expose
the contract signature.

The queue updates themselves can be kept atomic within labels; the blocker
occurs earlier at the evaluator-visible action API. No `mode: pluscal`
submission and no PlusCal all-gates score are claimed.
