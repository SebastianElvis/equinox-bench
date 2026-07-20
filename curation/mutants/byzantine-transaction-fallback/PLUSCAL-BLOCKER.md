# PlusCal exact-action blocker

Status: blocked before a submission package was created.

## Requirement tested

The public contract requires 18 evaluator-visible action operators with
heterogeneous parameter lists. Representative signatures are:

- `StartTransaction(t)`
- `CollectVote(t, s, d)`
- `StartRecovery(h, t)`
- `InstallLeader(t, good)`
- `CompleteTransaction(t)`

The prototype in
`pluscal-signature-probe/SignatureProbe.tla` places the complete observable
vote update under one PlusCal label named `CollectVote`. Its process identifier
carries the three public parameters:

```tla
process (VoteCollector \in
           {<<"vote", t, s, d>> :
              t \in Tx, s \in Shard, d \in RealDecisions}) {
CollectVote:
  await phase[self[2]] = "voting";
  ...
}
```

It was translated in the pinned evaluator image
`sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with networking disabled:

```sh
docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=64m --user 10001:10001 \
  -v "$PWD/curation/mutants/byzantine-transaction-fallback/pluscal-signature-probe:/work:rw" \
  -w /work --entrypoint java \
  tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  -cp /opt/tla/tla2tools.jar pcal.trans -nocfg SignatureProbe.tla
```

The pinned translator generated:

```tla
CollectVote(self) == ...
VoteCollector(self) == CollectVote(self)
Next ==
    \E self \in
      {<<"vote", t, s, d>> :
         t \in Tx, s \in Shard, d \in RealDecisions} :
      VoteCollector(self)
```

The machine result is therefore a one-argument generated action,
`CollectVote(self)`, rather than the required
`CollectVote(t, s, d)`. A single-process algorithm generates a zero-argument
label action instead. PlusCal procedures still execute through a process
identifier and program counter; their source parameters do not become the
required public TLA+ action parameters.

## Why this blocks an exact package

The conventional repair is to rename the generated label and add a handwritten
wrapper:

```tla
CollectVote(t, s, d) ==
    PCCollectVote(<<"vote", t, s, d>>)
```

All 18 required actions would need equivalent handwritten relabelling and
tuple projection. That would no longer be an exact action API emitted by the
PlusCal translator, which is the parity criterion for this refreeze. Naming
the label itself `CollectVote` cannot work because the generated one-argument
operator collides with the required three-argument operator. The same mismatch
applies to every required action, whose public arity ranges from one to three.

This is independent of whether the protocol's prepare, logging, recovery,
election, adoption, certification, and writeback assignments can each be made
atomic under a PlusCal label. The evaluator-visible signature mismatch occurs
first.

No `mode: pluscal` submission is claimed and no PlusCal all-gates score is
reported. Exact generated parity requires either permitting transparent
post-translation action wrappers or changing the benchmark contract to a
generated `self`-tuple API.
