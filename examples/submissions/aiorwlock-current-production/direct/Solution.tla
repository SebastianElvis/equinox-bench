----------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, Integers, FiniteSets
CONSTANTS Task
ASSUME /\ Task # {}

VARIABLES V1,
          V2,
          V3

-----------------------------------------------------------------------------
O1 == /\ V3 \in [Task -> {"Read", "Write", "WriteRead", "Waiting", "Finished"}]
      /\ V1 >= 0
      /\ V2 >= 0 /\ V2 <= 2
Init == V3 = [t \in Task |-> "Waiting"] /\ V1 = 0 /\ V2 = 0
-----------------------------------------------------------------------------


Rlocked == V1 > 0
Wlocked == V2 > 0
Unlocked == V1 = 0 /\ V2 = 0

WOwn(t) == V3[t] \in {"Write"}

A1(t) == \/ /\  ~Wlocked
            /\ V3' = [V3 EXCEPT ![t] = "Read"]
            /\ V1' = V1 + 1
            /\ UNCHANGED V2
            /\ V3[t] \in {"Waiting"}
         \/ /\ WOwn(t)
            /\ V3' = [V3 EXCEPT ![t] = "WriteRead"]
            /\ V1' = V1 + 1
            /\ UNCHANGED V2

A2(t) == /\ Unlocked
         /\ V3' = [V3 EXCEPT ![t] = "Write"]
         /\ V2' = V2 + 1
         /\ UNCHANGED V1
         /\ V3[t] \in {"Waiting"}


A3(t) == \/ /\ Rlocked /\ V3[t] = "Read"
             /\ V1' = V1 - 1 /\ V3' = [V3 EXCEPT ![t] = "Finished"]
             /\ UNCHANGED V2
         \/ /\ Rlocked /\ V3[t] = "WriteRead"
             /\ V1' = V1 - 1 /\ V3' = [V3 EXCEPT ![t] = "Write"]
             /\ UNCHANGED V2

A4(t) == \/ /\ Wlocked /\ V3[t] = "Write"
             /\ V2' = V2 - 1 /\ V3' = [V3 EXCEPT ![t] = "Finished"]
             /\ UNCHANGED V1
         \/ /\ Wlocked /\ V3[t] = "WriteRead"
             /\ V2' = V2 - 1 /\ V3' = [V3 EXCEPT ![t] = "Read"]
             /\ UNCHANGED V1


(* Allow infinite stuttering to prevent deadlock. *)
A5 == /\ \A t \in Task: V3[t] = "Finished"
      /\ UNCHANGED <<V1, V2, V3>>
-----------------------------------------------------------------------------

Next == \E t \in Task: A1(t) \/ A2(t) \/ A3(t) \/ A4(t) \/ A5

Spec == Init /\ [][Next]_<<V1, V2, V3>>


Safety ==
    \A t1 \in Task : \A t2 \in (Task \ {t1}): ~
        (/\ V3[t1] \in {"Write", "WriteRead"}
         /\ V3[t2] \in {"Read", "Write", "WriteRead"})
-----------------------------------------------------------------------------

THEOREM Spec => [](O1 /\ Safety)
-----------------------------------------------------------------------------

=============================================================================
