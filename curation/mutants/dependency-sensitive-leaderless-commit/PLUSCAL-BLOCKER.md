# PlusCal exact-action blocker

Status: blocked before a submission package was created.

## Requirement tested

The public contract requires these exact action operators and arities:

- `Submit(p, c)`
- `ReceivePreAccept(r, p)`
- `FastCommit(p)`
- `EnterSlow(p)`
- `ReceiveAccept(r, p)`
- `SlowCommit(p)`
- `Learn(r, p)`
- `StartRecovery(r, p)`
- `ReplyPrepare(r, p)`
- `FinishRecovery(p)`

The prototype in `pluscal-signature-probe/SignatureProbe.tla` puts the complete
observable update of a submission under one PlusCal label named `Submit`. Its
process identifier carries both public parameters:

```tla
process (Submitter \in {<<"submit", p, c>> : p \in Node, c \in Command}) {
Submit:
  await phase[self[2]] = "idle";
  phase[self[2]] := "preaccepted";
}
```

It was translated in the pinned evaluator image
`sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with networking disabled:

```sh
docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=64m --user 10001:10001 \
  -v "$PWD/curation/mutants/dependency-sensitive-leaderless-commit/pluscal-signature-probe:/work:rw" \
  -w /work --entrypoint java \
  sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  -cp /opt/tla/tla2tools.jar pcal.trans -nocfg SignatureProbe.tla
```

The pinned PlusCal translator generated:

```tla
Submit(self) == ...
Submitter(self) == Submit(self)
Next ==
    \E self \in {<<"submit", p, c>> : p \in Node, c \in Command} :
      Submitter(self)
```

Thus a multiprocess PlusCal label has the generated signature `Submit(self)`,
not the contract signature `Submit(p, c)`. A single-process algorithm instead
generates a zero-argument label action and existentially binds `p` and `c`
inside it. Procedures also execute through a process identifier and program
counter; they do not generate a public action with the procedure's source
parameters as the TLA+ action parameters.

## Why this blocks an exact package

The conventional repair would rename the label and add a handwritten wrapper:

```tla
Submit(p, c) == PSubmit(<<"submit", p, c>>)
```

Every other required action would need the same relabelling/tuple projection.
That is precisely the wrapper-relabelling construction excluded by this
prototype request. Naming the PlusCal label itself `Submit` cannot work,
because the generated one-argument operator then collides with the required
two-argument operator. The heterogeneous required arities make a uniform
generated `self` signature insufficient.

The atomic fast-path commit, slow-path dependency merge, and recovery merge can
each be kept within one PlusCal label; no split action is inherently necessary
for their assignments. The blocker occurs earlier at the evaluator-visible
action API: the generated actions cannot expose the required parameter lists.

No `mode: pluscal` submission is claimed, and no all-gates score was run. An
exact package requires either permitting transparent post-translation action
wrappers or changing the benchmark interface to a generated `self`-tuple API.
Neither change is authorized here.
