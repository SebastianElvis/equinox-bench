# Prompt-to-source lexical overlap, measured

`docs/DATASET.md` states that the release check compares prompt n-grams against
the source by hand and that no command does it. This is that measurement for
the six scored tasks. Script: `.context/measure_prompt_overlap.py`.

## Method

Normalize both texts to lowercase word tokens. Compare the scored `prompt.md`
against two datasets built from the pinned imports of the same task: every
imported `.tla` file, and every imported document. Report the share of prompt
n-grams that also occur in the dataset. Then list every distinctive identifier
of the source source that also occurs in the prompt, and classify it.

## Result: no shared phrasing

| Task | 8-grams vs TLA | 8-grams vs docs | 5-grams vs TLA |
|---|---|---|---|
| chang-roberts-election | 0.00% | 0.00% | 0.00% |
| priority-message-resource-pool | 0.00% | 0.00% | 0.00% |
| readers-writers-fifo | 0.00% | 0.00% | 0.00% |
| ring-credit-termination | 0.00% | 0.00% | 0.34% |
| sequence-ring-multicast | 0.00% | 0.00% | 0.00% |
| transaction-commit | 0.00% | 0.00% | 0.39% |

No prompt shares an 8-token sequence with its source. The prompts are not
transcriptions of the specification or of the source prose.

## Result: identifiers are the declared interface, with four exceptions

A prompt must name the observable interface, because the submission has to
expose it. Those names are therefore expected, not leaks.

| Task | identifiers in prompt | declared in interface | TLA+ keyword | unexplained |
|---|---|---|---|---|
| chang-roberts-election | 1 | 0 | 0 | `PlusCal` |
| priority-message-resource-pool | 2 | 1 | 1 | none |
| readers-writers-fifo | 0 | 0 | 0 | none |
| ring-credit-termination | 4 | 1 | 1 | `TypeOK`, `StateConstraint` |
| sequence-ring-multicast | 6 | 4 | 1 | `StateConstraint` |
| transaction-commit | 7 | 7 | 0 | none |

Four unexplained appearances across six tasks. Three are conventional TLA+
names that carry no protocol behavior: `TypeOK` names a type invariant in most
TLA+ specifications, and `StateConstraint` names a finite bound. The fourth is
the language name `PlusCal`, which `TODO.md` already records as stale wording
in 153 prompts, because the evaluation system now accepts direct TLA+ only.

No prompt contains a protocol-distinctive identifier that the observable
interface does not require.

## What this does not establish

Low lexical overlap does not prove that a model has not seen the source. All
six scored tasks come from a public repository, so their specifications may sit
in training data regardless of how the prompt is worded. This measurement
bounds one leakage channel, the prompt itself. It says nothing about the other.
