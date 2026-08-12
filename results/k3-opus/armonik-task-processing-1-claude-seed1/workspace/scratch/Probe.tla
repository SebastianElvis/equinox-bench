-------------------------------- MODULE Probe --------------------------------
EXTENDS Solution

\* Only the legal lifecycle steps may occur.
LegalSteps ==
  [][ \A x \in Task :
        \/ V1'[x] = V1[x]
        \/ /\ V1[x] = O33
           /\ V1'[x] = O28
        \/ /\ V1[x] = O28
           /\ V1'[x] \in {O30, O27}
        \/ /\ V1[x] = O30
           /\ V1'[x] \in {O21, O27}
        \/ /\ V1[x] = O21
           /\ V1'[x] \in {O30, O27}
        \/ /\ V1[x] = O27
           /\ V1'[x] = O25 ]_vars

\* Should FAIL: a release step (assigned -> staged) is possible.
NoRelease == [][ \A x \in Task : ~(V1[x] = O21 /\ V1'[x] = O30) ]_vars

\* Should FAIL: a discard step (registered -> processed) is possible.
NoDiscard == [][ \A x \in Task : ~(V1[x] = O28 /\ V1'[x] = O27) ]_vars

\* Should FAIL: a discard step (staged -> processed) is possible.
NoDiscard2 == [][ \A x \in Task : ~(V1[x] = O30 /\ V1'[x] = O27) ]_vars

\* Should FAIL: one step may change several tasks at once.
NoMulti ==
  [][ \A x, y \in Task : (V1[x] # V1'[x] /\ V1[y] # V1'[y]) => x = y ]_vars

\* Should FAIL: nothing forces a task to leave the unknown state.
TooStrongA == \A x \in Task : <>(V1[x] = O25)

\* Should FAIL: nothing forces a staged task to be assigned.
TooStrongB == \A x \in Task : [](V1[x] = O30 => <>(V1[x] = O21))

\* Should FAIL: nothing forces a registered task to be staged.
TooStrongC == \A x \in Task : [](V1[x] = O28 => <>(V1[x] = O30))
==============================================================================
