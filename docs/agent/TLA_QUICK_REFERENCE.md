# Offline TLA+ quick reference

## Module and state machine

```tla
---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets
CONSTANT Proc
VARIABLES x, pc
vars == <<x, pc>>

Init == ...
Action(p) == /\ guard
             /\ x' = ...
             /\ UNCHANGED pc
Next == \E p \in Proc : Action(p)
Spec == Init /\ [][Next]_vars
=================================================
```

Every action must constrain every variable, either with a primed expression or
`UNCHANGED`. `[A]_v` permits an `A` step or stuttering of tuple `v`.

## Common expressions

- Functions: `[p \in Proc |-> value]`
- Function update: `[f EXCEPT ![p] = value]`
- Set filter: `{p \in Proc : predicate}`
- Record: `[field |-> value]`; sequence: `<<a, b>>`
- Existential/universal: `\E p \in S : P`, `\A p \in S : P`
- Enabledness: `ENABLED Action(p)`
- Temporal: `[]P`, `<>P`, `P ~> Q`
- Weak/strong fairness: `WF_vars(Action(p))`, `SF_vars(Action(p))`

Weak fairness requires an action that remains continuously enabled to occur.
Strong fairness requires an action enabled infinitely often to occur. Choose
fairness from the prompt; stronger fairness can incorrectly remove behaviors.

## TLC configuration

```cfg
CONSTANT Proc = {p0, p1}
SPECIFICATION Spec
INVARIANT TypeOK
INVARIANT Safety
PROPERTY Liveness
```

Run:

```sh
java -cp "$TLAPLUS_JAR" tla2sany.SANY Solution.tla
java -cp "$TLAPLUS_JAR" tlc2.TLC -cleanup -workers 1 \
  -config Solution.cfg Solution
```

## Benchmark-specific requirements

Use module name `Solution`. Keep every required observable variable, action
signature, and operator exact. Auxiliary state is allowed, but must be fully
initialized and updated. Do not weaken the model to make TLC pass: hidden tests
check positive reachability, forbidden behaviors, action coverage, safety,
liveness, and parameter variations.


## The submission manifest

Write `submission.json` beside `Solution.tla`. The scorer rejects any other
key, so use exactly these four:

```json
{
  "schema_version": "1.0",
  "entry_module": "Solution",
  "configurations": ["Solution.cfg"],
  "auxiliary_files": []
}
```

`entry_module` names the module without the `.tla` suffix. `configurations`
lists exactly one `.cfg` file that the scorer runs. `auxiliary_files` lists
every remaining regular file in the submission directory, such as a helper
module, a scratch probe, or a script. The scorer archives these files. It does
not execute an auxiliary file. Each path stays inside the submission
directory.

Do not use `.DS_Store`, `__pycache__`, or a `.pyc` file. The scorer reserves
these names for runtime artifacts. Do not supply a TLA+ standard module such as
`Naturals.tla`. The scorer supplies the standard modules.

The scorer rejects an undeclared file. Create the two fixed core files,
`Solution.tla` and `submission.json`. Put `Solution.cfg` in `configurations`.
Put every other file in `auxiliary_files`. Delete the files you do not want
scored.
