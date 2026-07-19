# Ring-credit candidate-property refreeze

Status: direct oracle machine-audited locally and in pinned Docker; genuine
PlusCal evidence pending.

## Contract repair

Prompt version 1.1 publishes the exact aliases already used by the oracle:

- `Worker == 0..(N - 1)`;
- `Color == {"white", "black"}`.

All seven observable variable types now use those aliases. The quoted color
strings are distinguished explicitly from unquoted model values.

## Prepared property checks

- `candidate-safety.cfg` executes candidate-authored `Safety` independently
  of `HiddenSafety`.
- `candidate-liveness.cfg` executes candidate-authored `Liveness` under
  candidate-authored `Spec`.
- `candidate-liveness-unfair.cfg` requires the same candidate property to
  reject a terminated execution that can stutter forever when token fairness
  is removed.
- `required-fairness.cfg` checks that candidate `Spec` entails collective
  weak fairness for `StartRound` or any `PassToken(i)`.

The existing hidden safety, hidden liveness, unfair, start-only, and pass-only
checks remain authoritative.

## Property counterfactuals

- `Safety == FALSE` fails only the safety gate; hidden safety continues to
  pass.
- `Liveness == FALSE` fails only the liveness gate.
- The correct candidate `Liveness` fails under the unfair-stutter
  configuration, and candidate `Spec` entails the required system fairness.
- The existing fairness-omission mutant fails execution, liveness, and the
  required-fairness checks, as well as downstream semantic gates.

The direct oracle passes all ten gates at task digest
`sha256:6560b5ee68633da8ae052031c021da0aa9eba20fac413b2e3ffda17e05fb1899`,
including 2/2 safety and 7/7 liveness checks. All 40 traces validate. Ten
mutants are directly trace-distinguished; the two remaining mutants,
`pass-keeps-worker-color` and `omit-system-fairness`, are killed by their
fresh full-score results, yielding 12/12 retained-mutant discrimination.

## Auxiliary-state caveat

The unfair variants use `UnfairSpec == Init /\ [][Next]_Obs`, where `Obs`
contains the seven required observables. This preserves the task's historical
evaluator design but may not fully constrain a candidate's optional auxiliary
variables. Candidate `Spec`, candidate safety/liveness, hidden fair progress,
and required-fairness entailment are checked directly and remain auxiliary
state compatible. The projected unfair checks should be redesigned before
claiming unrestricted auxiliary-state support.

## PlusCal release blocker

No PlusCal golden exists for this task. This milestone does not label a copied
or hand-transcribed TLA+ module as PlusCal. A genuine PlusCal algorithm must be
written, translated with the pinned translator, and shown equivalent before
the task satisfies direct/PlusCal parity.

The direct oracle independently passes all ten gates in the pinned,
network-disabled evaluator image at the same task digest. The Docker result is
`direct-docker-refreeze.json`, with SHA-256
`5073b007ed08edfbc8c24a441c50e19218ca828aad9cc2b95b6fe14d58632777`.
