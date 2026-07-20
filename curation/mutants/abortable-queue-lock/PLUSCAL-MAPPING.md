# Abortable queue lock PlusCal semantic mapping

## Status

`examples/submissions/abortable-queue-lock/pluscal/` is a genuinely authored
PlusCal algorithm translated by the pinned TLA+ Tools 1.7.4 translator. It is
not a direct-TLA+ module relabelled as PlusCal. At frozen task digest
`sha256:b6ff4d6ec20cc9068bcaa6af651df70907ca5d3306d490350c190c0afcc92478`,
the translated package and the direct oracle pass all ten gate families both
locally and in the pinned networkless evaluator image.

## State and atomic actions

The PlusCal algorithm declares exactly the 17 observable state variables:
`phase`, `queue`, `tail`, `pred`, `succ`, `owner`, `repairing`, `prevFixed`,
`nextFixed`, `budget`, `grant`, `outcome`, `attempts`, `acquisitions`,
`timeouts`, `entered`, and `cancelled`. Every loop has one label, so the
translator introduces no observable program-counter variable and each loop
body remains one atomic protocol action.

Twelve disjoint tagged process sets provide a one-to-one mapping to the
required API:

| Required action | Generated process action | Tagged identifier |
|---|---|---|
| `BeginTry(p)` | `BeginAgent` | `<<"begin", p>>` |
| `WaitTick(p)` | `TickAgent` | `<<"tick", p>>` |
| `GrantHead(p)` | `GrantAgent` | `<<"grant", p>>` |
| `EnterCritical(p)` | `EnterAgent` | `<<"enter", p>>` |
| `RequestTimeout(p)` | `TimeoutAgent` | `<<"timeout", p>>` |
| `RepairPredecessor(p)` | `RepairPredAgent` | `<<"repair-pred", p>>` |
| `RepairSuccessor(p)` | `RepairSuccAgent` | `<<"repair-succ", p>>` |
| `DetachTimedOut(p)` | `DetachAgent` | `<<"detach", p>>` |
| `FinishTimeout(p)` | `FinishTimeoutAgent` | `<<"finish-timeout", p>>` |
| `BeginRelease(p)` | `BeginReleaseAgent` | `<<"begin-release", p>>` |
| `PassOrFree(p)` | `PassAgent` | `<<"pass", p>>` |
| `FinishRelease(p)` | `FinishReleaseAgent` | `<<"finish-release", p>>` |

`BeginAgent` is intentionally not fair, matching the direct model: clients
need not begin another attempt. The other eleven process families are weakly
fair, exactly matching the direct `Fairness` operator. Full-function
assignments in enqueue and handoff preserve simultaneous updates to both
ends of a link and do not introduce intermediate projected states.

## Reproduction

The source was translated with:

```sh
java -cp tools/tla2tools.jar pcal.trans -nocfg \
  examples/submissions/abortable-queue-lock/pluscal/Solution.tla
```

Direct and translated PlusCal each explore 30,300 aggregate distinct states,
validate all 40 traces, exercise every required action and phase, and pass
the five liveness/fairness checks. Their configured projected state spaces
and every gate verdict are identical.

