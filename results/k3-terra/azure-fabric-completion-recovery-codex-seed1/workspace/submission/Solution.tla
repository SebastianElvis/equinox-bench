---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

vars == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

ConnectionStates ==
    {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}

SlotStates == {"Unused", "Issued", "Completed", "Failed"}

Kinds == {"None", "Zc", "NonZc"}

IssueKinds == {"Zc", "NonZc"}

LateRecords == [id : Ids, generation : Nat]

LateRecord(i, g) == [id |-> i, generation |-> g]

LiveIds == {i \in Ids : V11[i] = "Issued"}

FirstZcResult(i) ==
    /\ V7[i] = "Zc"
    /\ V3[i] = 1
    /\ V9[i] = TRUE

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
    /\ ((V2 = "Connecting" /\ V2' = "Handshaking")
        \/ (V2 = "Handshaking" /\ V2' = "Established"))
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
    /\ k \in IssueKinds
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
    /\ UNCHANGED V2
    /\ UNCHANGED V4
    /\ V6' = V6 + 1
    /\ V10' = V10 + 1
    /\ UNCHANGED V8

A4(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "Zc"
    /\ V3[i] = 0
    /\ V9[i] = FALSE
    /\ V1[i] = TRUE
    /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]

A6(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ FirstZcResult(i)
    /\ V1[i] = TRUE
    /\ V5 > 0
    /\ V10 > 0
    /\ V11' = [V11 EXCEPT ![i] = "Completed"]
    /\ UNCHANGED V7
    /\ V3' = [V3 EXCEPT ![i] = 2]
    /\ UNCHANGED V9
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ UNCHANGED V4
    /\ UNCHANGED V6
    /\ V10' = V10 - 1
    /\ UNCHANGED V8
    /\ UNCHANGED V2

A3(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "NonZc"
    /\ V3[i] = 0
    /\ V9[i] = FALSE
    /\ V1[i] = TRUE
    /\ V5 > 0
    /\ V10 > 0
    /\ V11' = [V11 EXCEPT ![i] = "Completed"]
    /\ UNCHANGED V7
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ UNCHANGED V4
    /\ UNCHANGED V6
    /\ V10' = V10 - 1
    /\ UNCHANGED V8
    /\ UNCHANGED V2

A7(i) ==
    /\ i \in Ids
    /\ V2 = "TearingDown"
    /\ V11[i] = "Issued"
    /\ V1[i] = TRUE
    /\ V5 > 0
    /\ V10 > 0
    /\ IF FirstZcResult(i)
          THEN /\ LateRecord(i, V4[i]) \notin V8
               /\ V8' = V8 \cup {LateRecord(i, V4[i])}
               /\ V10' = V10
          ELSE /\ V8' = V8
               /\ V10' = V10 - 1
    /\ V11' = [V11 EXCEPT ![i] = "Failed"]
    /\ UNCHANGED V7
    /\ UNCHANGED V3
    /\ UNCHANGED V9
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ UNCHANGED V4
    /\ UNCHANGED V6
    /\ UNCHANGED V2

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
    /\ UNCHANGED V5
    /\ V4' = [V4 EXCEPT ![i] = V4[i] + 1]
    /\ UNCHANGED V6
    /\ UNCHANGED V10
    /\ UNCHANGED <<V2, V8>>

Next ==
    \/ A2
    \/ A1
    \/ A8
    \/ A10
    \/ \E i \in Ids : \E k \in IssueKinds : A9(i, k)
    \/ \E i \in Ids : A4(i)
    \/ \E i \in Ids : A6(i)
    \/ \E i \in Ids : A3(i)
    \/ \E i \in Ids : A7(i)
    \/ \E lc \in V8 : A5(lc)
    \/ \E i \in Ids : A11(i)

O1 ==
    /\ V5 = Cardinality(LiveIds)
    /\ V5 <= MaxInflight

O2 == V6 <= MaxOps

O3 ==
    \A i \in Ids :
        []((V11[i] = "Issued") ~>
           ((V11[i] = "Completed") \/ (V11[i] = "Failed")))

O4 ==
    \A i \in Ids : V9[i] = (V3[i] > 0)

O5 ==
    \A i \in Ids :
        (V11[i] = "Unused") =>
            /\ V7[i] = "None"
            /\ V3[i] = 0
            /\ V9[i] = FALSE
            /\ V1[i] = FALSE

O6 ==
    \A lc \in V8 :
        (V4[lc.id] # lc.generation) \/ (V11[lc.id] = "Failed")

O7 == V5 <= V10

O8 ==
    \A i \in Ids : V1[i] = (V11[i] = "Issued")

O9 ==
    \A i \in Ids :
        (V11[i] = "Completed") =>
            /\ V9[i] = TRUE
            /\ V1[i] = FALSE
            /\ ((V7[i] = "NonZc" /\ V3[i] = 1)
                \/ (V7[i] = "Zc" /\ V3[i] = 2))

O10 ==
    /\ V10 = V5 + Cardinality(V8)
    /\ V10 <= MaxInflight

O11 ==
    \A i \in Ids :
        (V11[i] = "Failed") =>
            /\ V1[i] = FALSE
            /\ ((V7[i] = "NonZc" /\ V3[i] = 0 /\ V9[i] = FALSE)
                \/ (V7[i] = "Zc" /\ V3[i] \in 0..1))

O12 ==
    \A i \in Ids :
        (V11[i] = "Issued") =>
            /\ V1[i] = TRUE
            /\ ((V7[i] = "NonZc" /\ V3[i] = 0 /\ V9[i] = FALSE)
                \/ (V7[i] = "Zc" /\ V3[i] \in 0..1))

O13 ==
    \A lc \in V8 :
        /\ lc.generation <= V4[lc.id]
        /\ (V11[lc.id] = "Issued" => V4[lc.id] # lc.generation)
        /\ (V11[lc.id] = "Completed" => V4[lc.id] # lc.generation)

O14 ==
    /\ V5 <= MaxInflight
    /\ V10 <= MaxInflight
    /\ V6 <= MaxOps

O15 ==
    /\ IsFiniteSet(Ids)
    /\ MaxInflight \in Nat
    /\ MaxOps \in Nat
    /\ V2 \in ConnectionStates
    /\ V11 \in [Ids -> SlotStates]
    /\ V7 \in [Ids -> Kinds]
    /\ V3 \in [Ids -> (0..2)]
    /\ V9 \in [Ids -> BOOLEAN]
    /\ V1 \in [Ids -> BOOLEAN]
    /\ V5 \in Nat
    /\ V4 \in [Ids -> Nat]
    /\ V6 \in Nat
    /\ V10 \in Nat
    /\ V8 \subseteq LateRecords

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A i \in Ids : WF_vars(A3(i))
    /\ \A i \in Ids : WF_vars(A4(i))
    /\ \A i \in Ids : WF_vars(A6(i))

=================================================
