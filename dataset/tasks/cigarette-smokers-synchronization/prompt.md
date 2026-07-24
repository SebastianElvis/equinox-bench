# Natural-language formalization task

## Model

Model the cigarette-smokers synchronization problem. `Ingredients` is a
finite set whose members identify both ingredients and the smoker having an
unlimited supply of that ingredient. Every member of `Offers` is a subset of
`Ingredients` missing exactly one ingredient.

## State

`smokers` maps every ingredient to a record containing the Boolean field
`smoking`. `dealer` is either one offer or the empty set. Initially nobody is
smoking and the dealer nondeterministically selects an offer.

## Shared-memory interaction

The dealer makes available all ingredients in one offer. The unique smoker
whose own ingredient completes that offer may smoke. `ChooseOne(S, P(_))`
selects the unique member of `S` satisfying predicate `P`.

## Transitions

`startSmoking` requires a nonempty dealer offer. It atomically marks exactly
the smoker whose own ingredient completes the full ingredient set as smoking
and clears the dealer offer. `stopSmoking` requires an empty dealer; it
selects the unique current smoker, marks that smoker inactive, and
nondeterministically installs a new offer. `Next` chooses either action and
`Spec` permits stuttering. `FairSpec` additionally requires weak fairness of
`Next`.

## Faults

There are no crashes, ingredient loss, simultaneous dealer offers, dynamic
smokers, or weak-memory effects.

## Fairness

`Spec` imposes no fairness. `FairSpec` requires that `Next` eventually occurs
when it remains continuously enabled.

## Properties

`OffersAssumption` requires every offer to be a subset of `Ingredients` with
cardinality one less than the full set. `TypeOK` checks the smoker-record and
dealer domains. `AtMostOne` requires at most one smoker to be active.
`IngredientsVal` supplies three concrete ingredient model values, and
`OffersVal` supplies every subset formed by removing one of them.

## Observable Interface

Expose exactly:

- Constants: `Ingredients`, `Offers`
- Variables: `smokers`, `dealer`
- Actions: `startSmoking`, `stopSmoking`
- Operators: `OffersAssumption`, `TypeOK`, `ChooseOne(S, P(_))`, `Init`, `Next`,
  `Spec`, `FairSpec`, `AtMostOne`, `IngredientsVal`, `OffersVal`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[checker-facing model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CigaretteSmokers/APCigaretteSmokers.tla),
[protocol model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CigaretteSmokers/CigaretteSmokers.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/CigaretteSmokers/README.md).
