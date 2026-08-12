------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

ASSUME /\ IsFiniteSet(Ids)
       /\ MaxInflight \in Nat
       /\ MaxOps \in Nat

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

O13 == {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}
O14 == {"Unused", "Issued", "Completed", "Failed"}
O2  == {"None", "Zc", "NonZc"}
O7  == {"Zc", "NonZc"}
O9  == [id : Ids, gen : 0..MaxOps]

O5 == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

Init ==
    /\ V2 = "Connecting"
    /\ V11 = [i \in Ids |-> "Unused"]
    /\ V7 = [i \in Ids |-> "None"]
    /\ V3 = [i \in Ids |-> 0]
    /\ V9 = [i \in Ids |-> FALSE]
    /\ V1 = [i \in Ids |-> FALSE]
    /\ V5 = 0
    /\ V4 = [i \in Ids |-> 0]
    /\ V6 = 0
    /\ V10 = 0
    /\ V8 = {}

A2 ==
    /\ V2 \in {"Connecting", "Handshaking"}
    /\ V2' = IF V2 = "Connecting" THEN "Handshaking" ELSE "Established"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A1 ==
    /\ V2 = "Established"
    /\ V2' = "TearingDown"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A8 ==
    /\ V2 = "TearingDown"
    /\ V5 = 0
    /\ V2' = "Down"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A10 ==
    /\ V2 = "Down"
    /\ V2' = "Connecting"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

A9(i, k) ==
    /\ i \in Ids
    /\ k \in O7
    /\ V2 = "Established"
    /\ V11[i] = "Unused"
    /\ V5 < MaxInflight
    /\ V6 < MaxOps
    /\ V11' = [V11 EXCEPT ![i] = "Issued"]
    /\ V7' = [V7 EXCEPT ![i] = k]
    /\ V3' = [V3 EXCEPT ![i] = 0]
    /\ V9' = [V9 EXCEPT ![i] = FALSE]
    /\ V1' = [V1 EXCEPT ![i] = TRUE]
    /\ V5' = V5 + 1
    /\ V6' = V6 + 1
    /\ V10' = V10 + 1
    /\ UNCHANGED <<V2, V4, V8>>

A4(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "Zc"
    /\ V3[i] = 0
    /\ V9[i] = FALSE
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]
    /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

A6(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "Zc"
    /\ V3[i] = 1
    /\ V9[i] = TRUE
    /\ V11' = [V11 EXCEPT ![i] = "Completed"]
    /\ V3' = [V3 EXCEPT ![i] = 2]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ V10' = V10 - 1
    /\ UNCHANGED <<V2, V7, V9, V4, V6, V8>>

A3(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "NonZc"
    /\ V3[i] = 0
    /\ V9[i] = FALSE
    /\ V11' = [V11 EXCEPT ![i] = "Completed"]
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ V10' = V10 - 1
    /\ UNCHANGED <<V2, V7, V4, V6, V8>>

A7(i) ==
    LET lc == [id |-> i, gen |-> V4[i]]
    IN  /\ i \in Ids
        /\ V2 = "TearingDown"
        /\ V11[i] = "Issued"
        /\ (V7[i] = "Zc" /\ V3[i] = 1) => lc \notin V8
        /\ V11' = [V11 EXCEPT ![i] = "Failed"]
        /\ V1' = [V1 EXCEPT ![i] = FALSE]
        /\ V5' = V5 - 1
        /\ V8' = IF V7[i] = "Zc" /\ V3[i] = 1
                  THEN V8 \cup {lc}
                  ELSE V8
        /\ V10' = IF V7[i] = "Zc" /\ V3[i] = 1
                   THEN V10
                   ELSE V10 - 1
        /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

A5(lc) ==
    /\ lc \in V8
    /\ V10 > 0
    /\ V8' = V8 \ {lc}
    /\ V10' = V10 - 1
    /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

A11(i) ==
    /\ i \in Ids
    /\ V11[i] \in {"Completed", "Failed"}
    /\ V11' = [V11 EXCEPT ![i] = "Unused"]
    /\ V7' = [V7 EXCEPT ![i] = "None"]
    /\ V3' = [V3 EXCEPT ![i] = 0]
    /\ V9' = [V9 EXCEPT ![i] = FALSE]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V4' = [V4 EXCEPT ![i] = @ + 1]
    /\ UNCHANGED <<V2, V5, V6, V10, V8>>

Next ==
    \/ A2
    \/ A1
    \/ A8
    \/ A10
    \/ \E i \in Ids : \E k \in O7 : A9(i, k)
    \/ \E i \in Ids : A4(i)
    \/ \E i \in Ids : A6(i)
    \/ \E i \in Ids : A3(i)
    \/ \E i \in Ids : A7(i)
    \/ \E lc \in V8 : A5(lc)
    \/ \E i \in Ids : A11(i)

O15 ==
    /\ V2 \in O13
    /\ V11 \in [Ids -> O14]
    /\ V7 \in [Ids -> O2]
    /\ V3 \in [Ids -> 0..2]
    /\ V9 \in [Ids -> BOOLEAN]
    /\ V1 \in [Ids -> BOOLEAN]
    /\ V5 \in Nat
    /\ V4 \in [Ids -> 0..MaxOps]
    /\ V6 \in 0..MaxOps
    /\ V10 \in Nat
    /\ V8 \subseteq O9

O1 ==
    /\ V5 = Cardinality({i \in Ids : V11[i] = "Issued"})
    /\ V5 <= MaxInflight

O10 == V10 = V5 + Cardinality(V8)

O6 ==
    /\ \A lc \in V8 :
          /\ lc.gen <= V4[lc.id]
          /\ lc.gen = V4[lc.id] =>
                /\ V11[lc.id] = "Failed"
                /\ V7[lc.id] = "Zc"
                /\ V3[lc.id] = 1
    /\ \A i \in Ids :
          V11[i] = "Issued" =>
              \A lc \in V8 : lc.id = i => lc.gen < V4[i]

O4 == \A i \in Ids : V9[i] <=> V3[i] \in 1..2

O11 ==
    \A i \in Ids :
        /\ (V11[i] = "Unused") <=> (V7[i] = "None")
        /\ V11[i] = "Unused" => V3[i] = 0
        /\ V11[i] = "Issued" =>
              /\ V7[i] \in O7
              /\ IF V7[i] = "Zc" THEN V3[i] \in 0..1 ELSE V3[i] = 0
        /\ V11[i] = "Completed" =>
              \/ /\ V7[i] = "Zc"
                 /\ V3[i] = 2
              \/ /\ V7[i] = "NonZc"
                 /\ V3[i] = 1
        /\ V11[i] = "Failed" =>
              /\ V7[i] \in O7
              /\ IF V7[i] = "Zc" THEN V3[i] \in 0..1 ELSE V3[i] = 0

O8 == \A i \in Ids : V1[i] <=> V11[i] = "Issued"

O12 ==
    /\ O15
    /\ O1
    /\ O10
    /\ O6
    /\ O4
    /\ O11
    /\ O8
    /\ V5 <= V6
    /\ V10 <= V6

O3 ==
    \A i \in Ids :
        (V11[i] = "Issued") ~> (V11[i] \in {"Completed", "Failed"})

Spec ==
    /\ Init
    /\ [][Next]_O5
    /\ \A i \in Ids :
          /\ WF_O5(A4(i))
          /\ WF_O5(A6(i))
          /\ WF_O5(A3(i))

=============================================================================
