# Pre-TLC audit: priority-message-resource-pool

## Status

This is a static curation audit only. No Java, SANY, PlusCal translation, TLC,
Docker, evaluator API, or agent evaluation was run for this milestone.

## Exact observable contract

The manifest now publishes the exact alias used by the artifact-backed oracle:

```tla
Message == [kind : {"request", "allocate", "return"},
            client : Client,
            resources : SUBSET Resource]
```

This closes the previous undefined-type reference in `mail : SUBSET Message`.
The prompt also states that the quoted kind values and the three record field
names are part of the observable API.

## Candidate property diagnostics

The task requires candidate-authored `Safety` and `Liveness` operators. Hidden
source safety and liveness remain authoritative, but the check plan previously
did not execute those two candidate operators independently. The plan now adds
a one-client, one-resource `candidate-safety` invariant check and a
`candidate-liveness` temporal check under candidate `Spec`. The candidate
liveness check is recorded as an eighth fairness/lasso case.

## Frozen source evidence

The oracle package directory digest before this task-only edit was
`sha256:f4cf1e03ab2f64c2d61e47543def701853634c74609d7067e746cb305e1b2c38`.
The check manifest now pins that value.

The frozen evidence counts are:

- 20 positive traces;
- 20 negative traces;
- 12 retained semantic mutants; and
- 7 source fairness cases, plus the new candidate-declared liveness diagnostic.

Before this edit, the evidence file hashes were:

- `traces.yaml`: `51ada81a36ab016c7d03e9b998d817a18b52c6d1acd31f8ea237f218eaa02450`;
- `mutants.yaml`: `7c190e418946e75d9241ea46b1ea6680f365011d69080d96b35bddd672857b07`;
- `fairness-lassos.yaml`: `08ceedad1774779108082f8778348da78c04309515ccb6545648952aa6d2fdb0`;
- `RATIONALE.md`: `580ad3c50132c974b450f214f78dd65535ed3e68c183446f8d1a80054daec0a6`;
- fact sheet: `d2e6dd678131d15425e11259018307dbb4080d8f1fe3e0ea84ea981389c0e2b9`.

`RATIONALE.md` retains the pinned TLA+ Examples artifact links, MIT-license
link, local technical-note hash, the refinement-chain explanation, and the
task-specific reason for selection.

## Post-release execution plan

When toolchain execution is released for this task:

1. Run task validation and contract lint, then SANY-check all task and oracle
   modules.
2. Run the golden oracle directly with one TLC worker before any parallel
   evaluator run.
3. Exercise all 40 trace witnesses and all 12 retained mutants.
4. Verify that replacing candidate `Safety` or `Liveness` with `FALSE` fails
   only its intended diagnostic while hidden properties remain authoritative.
5. Execute all eight fairness/lasso cases and confirm the expected fair versus
   unfair verdicts.
6. Add and compare a genuine PlusCal reconstruction if one can preserve the
   exact seven-action observable API; otherwise record the action-boundary
   mismatch as an explicit blocker rather than relabeling direct TLA+.
