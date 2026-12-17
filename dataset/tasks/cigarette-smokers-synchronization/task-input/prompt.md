# Natural-language formalization task

## Model

Model a dealer and a group of smokers who share ingredients. `Ingredients` is a
finite set whose members identify both ingredients and the smoker having an
unlimited supply of that ingredient. Every member of `Offers` is a subset of
`Ingredients` missing exactly one ingredient.

## State

`V2` maps every ingredient to a record whose only field is the Boolean
`smoking`. `V1` is either one offer or the empty set. Initially nobody is
smoking and the dealer nondeterministically selects an offer.

## Shared-memory interaction

The dealer makes available all ingredients in one offer. The unique smoker
whose own ingredient completes that offer may smoke. `O2(S, P(_))`
selects the unique member of `S` satisfying predicate `P`.

## Transitions

`A1` requires a nonempty dealer offer. It atomically marks exactly
the smoker whose own ingredient completes the full ingredient set as smoking
and clears the dealer offer. `A2` requires an empty dealer; it
selects the unique current smoker, marks that smoker inactive, and
nondeterministically installs any offer, possibly the previous one. `Next` chooses either action and
`Spec` permits stuttering. `O3` additionally requires weak fairness of
`Next`.

## Faults

There are no crashes, ingredient loss, simultaneous dealer offers, dynamic
smokers, or weak-memory effects.

## Fairness

`Spec` imposes no fairness. `O3` requires that `Next` eventually occurs
when it remains continuously enabled.

## Properties

Require every offer to be a subset of `Ingredients` with cardinality one less
than the full set. `O6` checks the smoker-record and
dealer domains. `O1` requires at most one smoker to be active.
`O4` supplies three concrete ingredient strings, and
`O5` supplies every subset formed by removing one of them.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Ingredients`, `Offers`
- Variables: `V1`, `V2`
- Actions: `A1`, `A2`
- Operators: `Init`, `Next`, `O1`, `O2(S, P(_))`, `O3`, `O4`, `O5`, `O6`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
