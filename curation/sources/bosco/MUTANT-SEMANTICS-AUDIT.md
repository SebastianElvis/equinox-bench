# Bosco mutant-semantics audit

`audit_mutant_semantics.py` verifies that each retained mutant differs from
the oracle by exactly one declared source replacement and that undoing that
replacement recovers the oracle byte for byte.

The transition mutations are behaviorally effective:

| Mutant | Effective semantic difference |
|---|---|
| `weak-response-threshold` | Enables fallback with one fewer distinct responder; the action still changes `phase` and `result`. |
| `count-records-as-responders` | Enables fallback when two equivocations from one Byzantine identity inflate the record count; the action still changes `phase` and `result`. |
| `weak-high-threshold` | Adds an early-decision transition at three matching records in the four-node scope. |
| `strict-high-threshold` | Removes the intended four-record early-decision transition. |
| `weak-low-threshold` | Changes which value is uniquely above the fallback threshold and therefore changes the terminal result. |
| `strict-low-threshold` | Removes an intended unique-low fallback result and retains the proposal instead. |
| `forge-correct-vote` | Adds a previously absent receipt record under an unsent correct identity; the receive guard still requires that exact record to be absent. |
| `disallow-byzantine-equivocation` | Removes the transition adding a second, different record from one Byzantine sender. |
| `fallback-ignores-fast-priority` | Adds a terminal fallback transition while an early decision is enabled. |
| `fallback-always-proposal` | Changes the terminal result when the unique low-threshold value differs from the local proposal. |
| `fallback-arbitrary-tie` | Adds a terminal result different from the proposal in a low-threshold tie. |
| `send-arbitrary-value` | Adds the opposite-proposal record and changes `phase` to `"collect"`; because `Value` has exactly two elements and the process is still in `"propose"`, that opposite record has not previously been inserted by its one send action. |
| `omit-receive-fairness` | Adds infinite behaviors that perpetually postpone enabled correct-to-correct delivery. |
| `omit-completion-fairness` | Adds infinite behaviors that perpetually postpone enabled early or fallback completion. |

Thus no retained mutant's intended difference is merely unioning an existing
record into a set while leaving every observable unchanged. The exact-delta
audit is complemented by a machine-generated distinguishing trace and a
full evaluator result for each mutant.
