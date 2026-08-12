---------------------------- MODULE Solution ----------------------------
(* Single-reader single-writer double buffer: a wait-free writer and a     *)
(* lock-free reader communicate fixed-size objects through two shared      *)
(* slots and an atomically swapped control record.                        *)

EXTENDS Naturals, TLC

CONSTANTS kTotalIterationsCount, kObjectSize, defaultInitValue

SlotIndices == {1, 2}
Cells == 1..kObjectSize
Procs == {"Reader", "Writer"}

VARIABLES
    V1, V2, V3, V4, V5,
    V6, V7, V8, V9, V10, V11, V12,
    V13, V14, V15

vars == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

O1(value) == [c \in Cells |-> value]

O2(index) == IF index = 1 THEN 2 ELSE 1

O3(data) == \A i, j \in Cells : data[i] = data[j]

O4 ==
    /\ V1 \in SlotIndices
    /\ V2 \in [SlotIndices -> [Cells -> Nat]]
    /\ V3 \in [idx: SlotIndices, newdata: BOOLEAN, busy: BOOLEAN]
    /\ V4 \in Nat
    /\ V5 \in [Procs -> {"A1", "A2", "A3", "A4", "A5", "A6", "A7",
                          "A8", "A9", "A10", "A11", "Done"}]
    /\ V6 = defaultInitValue \/ V6 \in [idx: SlotIndices, newdata: BOOLEAN, busy: BOOLEAN]
    /\ V7 = defaultInitValue \/ V7 \in [idx: SlotIndices, newdata: BOOLEAN, busy: BOOLEAN]
    /\ V8 = defaultInitValue \/ V8 \in 1..(kObjectSize + 1)
    /\ V9 = defaultInitValue \/ V9 \in [Cells -> Nat]
    /\ V10 = defaultInitValue \/ V10 \in BOOLEAN
    /\ V11 \in 1..(kTotalIterationsCount + 1)
    /\ V12 \in Nat
    /\ V13 = defaultInitValue \/ V13 \in SlotIndices
    /\ V14 \in 1..(kTotalIterationsCount + 1)
    /\ V15 = defaultInitValue \/ V15 \in 1..(kObjectSize + 1)

O5 == V5["Reader"] = "Done" /\ V5["Writer"] = "Done"

Init ==
    /\ V1 \in SlotIndices
    /\ V2 = [s \in SlotIndices |-> O1(0)]
    /\ V3 = [idx |-> V1, newdata |-> FALSE, busy |-> FALSE]
    /\ V4 = 0
    /\ V5 = [p \in Procs |-> IF p = "Reader" THEN "A1" ELSE "A8"]
    /\ V6 = defaultInitValue
    /\ V7 = defaultInitValue
    /\ V8 = defaultInitValue
    /\ V9 = defaultInitValue
    /\ V10 = defaultInitValue
    /\ V11 = 1
    /\ V12 = 0
    /\ V13 = defaultInitValue
    /\ V14 = 1
    /\ V15 = defaultInitValue

-------------------------------------------------------------------------
(* Reader actions *)

A1 ==
    /\ V5["Reader"] = "A1"
    /\ IF V11 <= kTotalIterationsCount
       THEN /\ V8' = 1
            /\ V9' = O1(0)
            /\ V10' = FALSE
            /\ V11' = V11 + 1
            /\ V5' = [V5 EXCEPT !["Reader"] = "A2"]
       ELSE /\ V5' = [V5 EXCEPT !["Reader"] = "Done"]
            /\ UNCHANGED <<V8, V9, V10, V11>>
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V12, V13, V14, V15>>

A2 ==
    /\ V5["Reader"] = "A2"
    /\ V6' = V3
    /\ V5' = [V5 EXCEPT !["Reader"] = "A3"]
    /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

A3 ==
    /\ V5["Reader"] = "A3"
    /\ IF V6.newdata
       THEN /\ V6' = [V6 EXCEPT !.busy = FALSE]
            /\ V7' = [idx |-> O2(V6.idx), newdata |-> FALSE, busy |-> FALSE]
            /\ V5' = [V5 EXCEPT !["Reader"] = "A4"]
       ELSE /\ V5' = [V5 EXCEPT !["Reader"] = "A5"]
            /\ UNCHANGED <<V6, V7>>
    /\ UNCHANGED <<V1, V2, V3, V4, V8, V9, V10, V11, V12, V13, V14, V15>>

A4 ==
    /\ V5["Reader"] = "A4"
    /\ IF V3 # V6
       THEN /\ V6' = V3
            /\ V5' = [V5 EXCEPT !["Reader"] = "A3"]
            /\ UNCHANGED <<V3, V10>>
       ELSE /\ V3' = V7
            /\ V6' = V7
            /\ V10' = TRUE
            /\ V5' = [V5 EXCEPT !["Reader"] = "A5"]
    /\ UNCHANGED <<V1, V2, V4, V7, V8, V9, V11, V12, V13, V14, V15>>

A5 ==
    /\ V5["Reader"] = "A5"
    /\ IF V8 <= kObjectSize
       THEN /\ Assert(O3(V2[O2(V6.idx)]), "Torn shared slot detected before cell read")
            /\ V9' = [V9 EXCEPT ![V8] = V2[O2(V6.idx)][V8]]
            /\ V8' = V8 + 1
            /\ V5' = V5
       ELSE /\ V5' = [V5 EXCEPT !["Reader"] = "A6"]
            /\ UNCHANGED <<V8, V9>>
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V10, V11, V12, V13, V14, V15>>

A6 ==
    /\ V5["Reader"] = "A6"
    /\ Assert(O3(V9), "Torn reader local object detected after copy")
    /\ V5' = [V5 EXCEPT !["Reader"] = "A7"]
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

A7 ==
    /\ V5["Reader"] = "A7"
    /\ IF V10
       THEN /\ Assert(\A i \in Cells : V9[i] > V12,
                       "Reader observed new data that is not strictly newer")
            /\ V12' = V9[1]
       ELSE /\ V12' = V12
    /\ V5' = [V5 EXCEPT !["Reader"] = "A1"]
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V13, V14, V15>>

O6 == A1 \/ A2 \/ A3 \/ A4 \/ A5 \/ A6 \/ A7

-------------------------------------------------------------------------
(* Writer actions *)

A8 ==
    /\ V5["Writer"] = "A8"
    /\ IF V14 <= kTotalIterationsCount
       THEN /\ V14' = V14 + 1
            /\ V15' = 1
            /\ V5' = [V5 EXCEPT !["Writer"] = "A9"]
       ELSE /\ V5' = [V5 EXCEPT !["Writer"] = "Done"]
            /\ UNCHANGED <<V14, V15>>
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13>>

A9 ==
    /\ V5["Writer"] = "A9"
    /\ V13' = V3.idx
    /\ V3' = [V3 EXCEPT !.busy = TRUE]
    /\ V5' = [V5 EXCEPT !["Writer"] = "A10"]
    /\ UNCHANGED <<V1, V2, V4, V6, V7, V8, V9, V10, V11, V12, V14, V15>>

A10 ==
    /\ V5["Writer"] = "A10"
    /\ IF V15 <= kObjectSize
       THEN /\ V2' = [V2 EXCEPT ![V13][V15] = V4 + 1]
            /\ V15' = V15 + 1
            /\ V5' = V5
       ELSE /\ V5' = [V5 EXCEPT !["Writer"] = "A11"]
            /\ UNCHANGED <<V2, V15>>
    /\ UNCHANGED <<V1, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14>>

A11 ==
    /\ V5["Writer"] = "A11"
    /\ V3' = [V3 EXCEPT !.busy = FALSE, !.newdata = TRUE]
    /\ V4' = V4 + 1
    /\ V5' = [V5 EXCEPT !["Writer"] = "A8"]
    /\ UNCHANGED <<V1, V2, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

O7 == A8 \/ A9 \/ A10 \/ A11

-------------------------------------------------------------------------
(* Joint termination step *)

A12 ==
    /\ O5
    /\ UNCHANGED vars

Next == O6 \/ O7 \/ A12

Spec == Init /\ [][Next]_vars /\ WF_vars(O6) /\ WF_vars(O7)

O8 == <>O5

=============================================================================
