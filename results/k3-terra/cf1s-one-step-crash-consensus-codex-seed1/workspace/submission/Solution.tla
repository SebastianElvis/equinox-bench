------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals

CONSTANTS N, T, F

VARIABLES V4, V6, V5, V7, V1, V8, V2, V3

Proc == 1..N

Statuses == {"V0", "V1", "S0", "S1", "D0", "D1", "U0", "U1", "BYZ"}

vars == <<V4, V6, V5, V7, V1, V8, V2, V3>>

NTF ==
    /\ N \in Nat
    /\ T \in Nat
    /\ F \in Nat
    /\ N > 3 * T
    /\ T >= F
    /\ F >= 0

Init ==
    /\ NTF
    /\ V4 = 0
    /\ V6 = 0
    /\ V5 = 0
    /\ V7 = 0
    /\ V1 = 0
    /\ V8 \in [Proc -> {"V0", "V1"}]
    /\ V2 = [i \in Proc |-> 0]
    /\ V3 = [i \in Proc |-> 0]

\* The second branch does not constrain V7'.
A2(i) ==
    /\ i \in Proc
    /\ V1 < F
    /\ V8[i] # "BYZ"
    /\ V1' = V1 + 1
    /\ V8' = [V8 EXCEPT ![i] = "BYZ"]
    /\ UNCHANGED <<V4, V6, V2, V3>>
    /\ \/ /\ V8[i] = "V0"
          /\ V5' = V5 + 1
          /\ V7' = V7
       \/ /\ V8[i] = "V1"
          /\ V5 = V7 + 1
          /\ V5' = V5

A5(i) ==
    /\ i \in Proc
    /\ \/ /\ V8[i] = "V0"
          /\ V4' = V4 + 1
          /\ V8' = [V8 EXCEPT ![i] = "S0"]
          /\ UNCHANGED <<V6, V5, V7, V1, V2, V3>>
       \/ /\ V8[i] = "V1"
          /\ V6' = V6 + 1
          /\ V8' = [V8 EXCEPT ![i] = "S1"]
          /\ UNCHANGED <<V4, V5, V7, V1, V2, V3>>

A6(i) ==
    /\ i \in Proc
    /\ \/ /\ V2[i] < V4 + V5
          /\ V2' = [V2 EXCEPT ![i] = @ + 1]
          /\ UNCHANGED <<V4, V6, V5, V7, V1, V8, V3>>
       \/ /\ V3[i] < V6 + V7
          /\ V3' = [V3 EXCEPT ![i] = @ + 1]
          /\ UNCHANGED <<V4, V6, V5, V7, V1, V8, V2>>
       \/ /\ V2[i] = V4
          /\ V3[i] = V6
          /\ UNCHANGED vars

A1(i) ==
    /\ i \in Proc
    /\ V8[i] \in {"S0", "S1"}
    /\ V2[i] + V3[i] >= N - T
    /\ IF V2[i] >= N - T
          THEN V8' = [V8 EXCEPT ![i] = "D0"]
          ELSE IF V3[i] >= N - T
               THEN V8' = [V8 EXCEPT ![i] = "D1"]
               ELSE IF V8[i] = "S0"
                    THEN V8' = [V8 EXCEPT ![i] = "U0"]
                    ELSE V8' = [V8 EXCEPT ![i] = "U1"]
    /\ UNCHANGED <<V4, V6, V5, V7, V1, V2, V3>>

Next ==
    \E i \in Proc :
        \/ A6(i)
        \/ A5(i)
        \/ A1(i)
        \/ A2(i)
        \/ UNCHANGED vars

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ WF_vars(\E i \in Proc : A6(i))
    /\ WF_vars(\E i \in Proc : A5(i))
    /\ WF_vars(\E i \in Proc : A1(i))

\* These predicates select the two uniform initial proposal states.
A3 == \A i \in Proc : V8[i] = "V0"

A4 == \A i \in Proc : V8[i] = "V1"

O3 == \A i \in Proc : V8[i] \notin {"U0", "U1", "D1"}

O4 == \A i \in Proc : V8[i] \notin {"U0", "U1", "D0"}

O5 ==
    /\ V4 \in 0..N
    /\ V6 \in 0..N
    /\ V5 \in 0..F
    /\ V7 \in 0..F
    /\ V1 \in 0..F
    /\ V8 \in [Proc -> Statuses]
    /\ V2 \in [Proc -> (0..N)]
    /\ V3 \in [Proc -> (0..N)]

O1 == A3 => []O3

O2 == A4 => <>O4

=============================================================================
