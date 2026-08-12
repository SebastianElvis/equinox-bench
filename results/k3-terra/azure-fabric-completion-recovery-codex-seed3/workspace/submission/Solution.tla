---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS Ids, MaxInflight, MaxOps

VARIABLES V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8

vars == <<V2, V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

ConnectionStates ==
    {"Connecting", "Handshaking", "Established", "TearingDown", "Down"}

SlotStates == {"Unused", "Issued", "Completed", "Failed"}

Kinds == {"None", "Zc", "NonZc"}

Late(i, g) == [id |-> i, gen |-> g]

LateRecords == [id : Ids, gen : Nat]

Outstanding == {i \in Ids : V11[i] = "Issued"}

LateFailure(i) == /\ V7[i] = "Zc"
                  /\ V3[i] = 1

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

\* Move the connection through its normal startup states.
A2 ==
    /\ V2 \in {"Connecting", "Handshaking"}
    /\ V2' = IF V2 = "Connecting" THEN "Handshaking" ELSE "Established"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Start teardown from an established connection.
A1 ==
    /\ V2 = "Established"
    /\ V2' = "TearingDown"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Finish teardown only after all registry entries are gone.
A8 ==
    /\ V2 = "TearingDown"
    /\ V5 = 0
    /\ Outstanding = {}
    /\ V2' = "Down"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Reconnect.  Keep late zero-copy notifications in the ring.
A10 ==
    /\ V2 = "Down"
    /\ V2' = "Connecting"
    /\ UNCHANGED <<V11, V7, V3, V9, V1, V5, V4, V6, V10, V8>>

\* Reserve one registry entry, one submitted entry, and one buffer.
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
    /\ UNCHANGED V4
    /\ V6' = V6 + 1
    /\ V10' = V10 + 1
    /\ UNCHANGED V8
    /\ UNCHANGED V2

\* Deliver the result part of a zero-copy request.
A4(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "Zc"
    /\ V3[i] = 0
    /\ ~V9[i]
    /\ V1[i]
    /\ UNCHANGED <<V2, V11, V7, V1, V5, V4, V6, V10, V8>>
    /\ V3' = [V3 EXCEPT ![i] = 1]
    /\ V9' = [V9 EXCEPT ![i] = TRUE]

\* Deliver the notification part of a zero-copy request.
A6(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "Zc"
    /\ V3[i] = 1
    /\ V9[i]
    /\ V1[i]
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

\* Deliver and complete an ordinary request in one completion.
A3(i) ==
    /\ i \in Ids
    /\ V11[i] = "Issued"
    /\ V7[i] = "NonZc"
    /\ V3[i] = 0
    /\ ~V9[i]
    /\ V1[i]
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

\* Fail one issued request during teardown.
A7(i) ==
    /\ i \in Ids
    /\ V2 = "TearingDown"
    /\ V11[i] = "Issued"
    /\ V11' = [V11 EXCEPT ![i] = "Failed"]
    /\ UNCHANGED V7
    /\ UNCHANGED V3
    /\ UNCHANGED V9
    /\ V1' = [V1 EXCEPT ![i] = FALSE]
    /\ V5' = V5 - 1
    /\ UNCHANGED V4
    /\ UNCHANGED V6
    /\ V10' = IF LateFailure(i) THEN V10 ELSE V10 - 1
    /\ V8' = IF LateFailure(i)
              THEN V8 \cup {Late(i, V4[i])}
              ELSE V8
    /\ UNCHANGED V2

\* Consume one notification that belongs to a failed old generation.
A5(lc) ==
    /\ lc \in V8
    /\ V8' = V8 \ {lc}
    /\ V10' = V10 - 1
    /\ UNCHANGED <<V2, V11, V7, V3, V9, V1, V5, V4, V6>>

\* Make a terminal slot ready for a new generation.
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
    /\ UNCHANGED V8
    /\ UNCHANGED V2

Next ==
    \/ A2
    \/ A1
    \/ A8
    \/ A10
    \/ (\E i \in Ids, k \in {"Zc", "NonZc"} : A9(i, k))
    \/ (\E i \in Ids : A4(i))
    \/ (\E i \in Ids : A6(i))
    \/ (\E i \in Ids : A3(i))
    \/ (\E i \in Ids : A7(i))
    \/ (\E lc \in V8 : A5(lc))
    \/ (\E i \in Ids : A11(i))

O1 ==
    /\ V5 = Cardinality(Outstanding)
    /\ V5 <= MaxInflight

O2 == V6 <= MaxOps

O3 ==
    \A i \in Ids :
        (V11[i] = "Issued") ~> (V11[i] \in {"Completed", "Failed"})

O4 ==
    \A i \in Ids : V9[i] <=> (V3[i] > 0)

O5 == V10 <= MaxInflight

O6 ==
    \A lc \in V8 :
        /\ lc.id \in Ids
        /\ lc.gen <= V4[lc.id]
        /\ (V11[lc.id] = "Issued" => lc.gen # V4[lc.id])

O7 == Cardinality(V8) <= V10

O8 ==
    \A i \in Ids : V1[i] <=> (V11[i] = "Issued")

O9 ==
    V2 \in {"Connecting", "Handshaking", "Down"}
        => Outstanding = {}

O10 == V10 = V5 + Cardinality(V8)

O11 ==
    \A i \in Ids :
        /\ (V7[i] = "NonZc" => V3[i] \in 0..1)
        /\ (V3[i] = 2 <=>
                /\ V7[i] = "Zc"
                /\ V11[i] = "Completed")
        /\ (V11[i] = "Completed" =>
                IF V7[i] = "Zc" THEN V3[i] = 2 ELSE V3[i] = 1)

O12 ==
    /\ O1
    /\ O2
    /\ O4
    /\ O5
    /\ O6
    /\ O7
    /\ O8
    /\ O9
    /\ O10
    /\ O11
    /\ O13
    /\ O14
    /\ O15

O13 ==
    \A i \in Ids :
        V11[i] = "Unused" =>
            /\ V7[i] = "None"
            /\ V3[i] = 0
            /\ ~V9[i]
            /\ ~V1[i]

O14 ==
    \A i \in Ids :
        /\ (V7[i] = "None" <=> V11[i] = "Unused")
        /\ (V11[i] # "Unused" => V7[i] \in {"Zc", "NonZc"})

O15 ==
    /\ MaxInflight \in Nat
    /\ MaxOps \in Nat
    /\ V2 \in ConnectionStates
    /\ V11 \in [Ids -> SlotStates]
    /\ V7 \in [Ids -> Kinds]
    /\ V3 \in [Ids -> 0..2]
    /\ V9 \in [Ids -> BOOLEAN]
    /\ V1 \in [Ids -> BOOLEAN]
    /\ V5 \in 0..MaxInflight
    /\ V4 \in [Ids -> Nat]
    /\ V6 \in 0..MaxOps
    /\ V10 \in 0..MaxInflight
    /\ V8 \subseteq LateRecords

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A i \in Ids : WF_vars(A4(i))
    /\ \A i \in Ids : WF_vars(A6(i))
    /\ \A i \in Ids : WF_vars(A3(i))

====
