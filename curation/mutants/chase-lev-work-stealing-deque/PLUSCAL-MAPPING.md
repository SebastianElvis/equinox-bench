# Chase–Lev deque PlusCal semantic mapping

## Decision

The package in
`examples/submissions/chase-lev-work-stealing-deque/pluscal/` is a genuine
PlusCal implementation with a translator-generated TLA+ block. It passes every
gate with the same 60,161 aggregate distinct-state count as the direct oracle,
both locally and in the pinned networkless evaluator image. There is therefore
no PlusCal parity blocker for this task.

The source has 14 disjoint one-label process families: one for every required
atomic action. Process identifiers are tagged so values from `Item`, `Proc`,
and the singleton owner-action sets cannot collide. Because each loop body has
one label, the translator introduces no program-counter variable and preserves
each required action boundary.

## Exact action mapping

| Required action | Generated process action | Identifier |
|---|---|---|
| `BeginPush(v)` | `BeginPusher(self)` | `<<"begin-push", v>>` |
| `Grow` | `Grower(self)` | `"grow"` |
| `WriteBottom` | `BottomWriter(self)` | `"write-bottom"` |
| `PublishBottom` | `BottomPublisher(self)` | `"publish-bottom"` |
| `BeginPop` | `PopBeginner(self)` | `"begin-pop"` |
| `ReadPop` | `PopReader(self)` | `"read-pop"` |
| `ClaimPop` | `PopClaimer(self)` | `"claim-pop"` |
| `FinishPop` | `PopFinisher(self)` | `"finish-pop"` |
| `BeginSteal(p)` | `StealBeginner(self)` | `<<"begin-steal", p>>` |
| `ReadStealTop(p)` | `StealTopReader(self)` | `<<"read-steal-top", p>>` |
| `ReadStealBottom(p)` | `StealBottomReader(self)` | `<<"read-steal-bottom", p>>` |
| `ReadStealItem(p)` | `StealItemReader(self)` | `<<"read-steal-item", p>>` |
| `ClaimSteal(p)` | `StealClaimer(self)` | `<<"claim-steal", p>>` |
| `FinishSteal(p)` | `StealFinisher(self)` | `<<"finish-steal", p>>` |

The public wrappers add only the required domain guard and identifier
conversion. They do not combine actions or alter state updates.

`BeginPush`, `Grow`, `BeginPop`, and `BeginSteal` are ordinary processes, so
the generated `Spec` imposes no fairness on operation starts. The ten
continuation families are declared `fair`, producing the required weak
fairness obligations.

## Machine evidence

The final task digest is
`sha256:8e0aca3c4c09a6df1e6c3ea2ffa7e48196d66853e11f35a60f9bca770dae16c2`.
The direct submission digest is
`sha256:933dd930ec493cc950ca8c67d4d4058ee7dce78c1bacfe002f3f4d6930454d31`;
the PlusCal submission digest is
`sha256:272964336a67c8d335f85e13544b7cb21644bee720795c1ce1b614d514c4244a`.

Both packages pass all ten gate families in evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
Both admit all 20 positive traces, reject all 20 negative traces, pass all
configured liveness cases, and explore 60,161 aggregate distinct TLC states.

