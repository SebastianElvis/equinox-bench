------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

O2 == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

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
    /\ k \in {"Zc", "NonZc"}
    /\ V2 = "Established"
    /\ V11[i] = "Unused"
    /\ V5 < MaxInflight
    /\ V10 < MaxInflight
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
    /\ ~V9[i]
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]
    /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>

A6(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "Zc"
    /\ V3[i] = 1
    /\ V9[i]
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
    /\ ~V9[i]
    /\ V11' = [V11 EXCEPT ![i] = "Completed"]
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ V10' = V10 - 1
    /\ UNCHANGED <<V2, V7, V4, V6, V8>>

A7(i) ==
    LET late == V7[i] = "Zc" /\ V3[i] = 1
        old == [id |-> i, gen |-> V4[i]]
    IN
    /\ i \in Ids
    /\ V2 = "TearingDown"
    /\ V11[i] = "Issued"
    /\ V11' = [V11 EXCEPT ![i] = "Failed"]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ V10' = IF late THEN V10 ELSE V10 - 1
    /\ V8' = IF late THEN V8 \cup {old} ELSE V8
    /\ UNCHANGED <<V2, V7, V3, V9, V4, V6>>

A5(lc) ==
    /\ lc \in V8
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
    \/ \E i \in Ids : \E k \in {"Zc", "NonZc"} : A9(i, k)
    \/ \E i \in Ids : A4(i)
    \/ \E i \in Ids : A6(i)
    \/ \E i \in Ids : A3(i)
    \/ \E i \in Ids : A7(i)
    \/ \E lc \in V8 : A5(lc)
    \/ \E i \in Ids : A11(i)

O5 ==
    \A i \in Ids :
        /\ WF_O2(A4(i))
        /\ WF_O2(A6(i))
        /\ WF_O2(A3(i))

Spec == Init /\ [][Next]_O2 /\ O5

O3 ==
    \A i \in Ids :
        (V11[i] = "Issued") ~> (V11[i] \in {"Completed", "Failed"})

O15 ==
    /\ IsFiniteSet(Ids)
    /\ MaxInflight \in Nat
    /\ MaxOps \in Nat
    /\ V2 \in {"Connecting", "Handshaking", "Established",
                 "TearingDown", "Down"}
    /\ V11 \in [Ids -> {"Unused", "Issued", "Completed", "Failed"}]
    /\ V7 \in [Ids -> {"None", "Zc", "NonZc"}]
    /\ V3 \in [Ids -> 0..2]
    /\ V9 \in [Ids -> BOOLEAN]
    /\ V1 \in [Ids -> BOOLEAN]
    /\ V5 \in 0..MaxInflight
    /\ V4 \in [Ids -> Nat]
    /\ V6 \in 0..MaxOps
    /\ V10 \in 0..MaxInflight
    /\ V8 \subseteq [id : Ids, gen : Nat]

O1 ==
    /\ V5 = Cardinality({i \in Ids : V11[i] = "Issued"})
    /\ V5 <= MaxInflight

O10 ==
    /\ V10 = V5 + Cardinality(V8)
    /\ V10 <= MaxInflight

O6 ==
    \A lc \in V8 :
        /\ lc.gen <= V4[lc.id]
        /\ ~(V11[lc.id] = "Issued" /\ lc.gen = V4[lc.id])
        /\ (lc.gen = V4[lc.id]) =>
               (V11[lc.id] = "Failed" /\
                V7[lc.id] = "Zc" /\ V3[lc.id] = 1)

O4 ==
    \A i \in Ids :
        /\ V9[i] = (V3[i] \in {1, 2})
        /\ (V3[i] = 2) =>
               (V7[i] = "Zc" /\ V11[i] = "Completed")

O11 ==
    \A i \in Ids :
        /\ (V11[i] = "Unused") =>
               (V7[i] = "None" /\ V3[i] = 0 /\ ~V9[i] /\ ~V1[i])
        /\ (V11[i] = "Issued") =>
               /\ V7[i] \in {"Zc", "NonZc"}
               /\ V1[i]
               /\ IF V7[i] = "NonZc"
                     THEN V3[i] = 0
                     ELSE V3[i] \in {0, 1}
        /\ (V11[i] = "Completed") =>
               /\ ~V1[i]
               /\ V9[i]
               /\ \/ (V7[i] = "NonZc" /\ V3[i] = 1)
                  \/ (V7[i] = "Zc" /\ V3[i] = 2)
        /\ (V11[i] = "Failed") =>
               /\ ~V1[i]
               /\ \/ (V7[i] = "NonZc" /\ V3[i] = 0 /\ ~V9[i])
                  \/ (V7[i] = "Zc" /\ V3[i] \in {0, 1})

O8 ==
    \A i \in Ids : V1[i] = (V11[i] = "Issued")

O7 ==
    \A i \in Ids : (V7[i] = "None") = (V11[i] = "Unused")

O9 ==
    /\ V6 <= MaxOps
    /\ V5 <= V6
    /\ V10 <= MaxInflight

O13 ==
    /\ \A i \in Ids : V4[i] <= V6
    /\ Cardinality({i \in Ids : V11[i] # "Unused"}) <= V6

O14 ==
    \A i \in Ids :
        /\ (V7[i] = "NonZc") => V3[i] \in 0..1
        /\ V9[i] => V7[i] \in {"Zc", "NonZc"}

O12 ==
    /\ O15
    /\ O1
    /\ O10
    /\ O6
    /\ O4
    /\ O11
    /\ O8
    /\ O7
    /\ O9
    /\ O13
    /\ O14

=============================================================================
