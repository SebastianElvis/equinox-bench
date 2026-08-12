------------------------------- MODULE Solution -------------------------------
EXTENDS Integers, FiniteSets, TLC

CONSTANTS kTotalIterationsCount, kObjectSize, defaultInitValue

VARIABLES V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15

O1(value) == [cell \in 0..(kObjectSize - 1) |-> value]

O2(index) == IF index = 0 THEN 1 ELSE 0

O3(data) == \A cell \in 0..(kObjectSize - 1) : data[cell] = data[0]

O4 == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

O5 ==
    /\ V1 \in 0..1
    /\ V2 \in [0..1 -> [0..(kObjectSize - 1) -> Nat]]
    /\ V3 \in [idx : 0..1, newdata : BOOLEAN, busy : BOOLEAN]
    /\ V4 \in Nat
    /\ V5 \in [ {"reader", "writer"} ->
                 {"A1", "A2", "A3", "A4", "A5", "A6", "A7",
                  "A8", "A9", "A10", "A11", "Done"} ]
    /\ V6 \in {defaultInitValue} \cup [idx : 0..1, newdata : BOOLEAN, busy : BOOLEAN]
    /\ V7 \in {defaultInitValue} \cup [idx : 0..1, newdata : BOOLEAN, busy : BOOLEAN]
    /\ V8 \in {defaultInitValue} \cup Nat
    /\ V9 \in {defaultInitValue} \cup
              [0..(kObjectSize - 1) -> (Nat \cup {defaultInitValue})]
    /\ V10 \in {defaultInitValue} \cup BOOLEAN
    /\ V11 \in Nat
    /\ V12 \in Nat
    /\ V13 \in {defaultInitValue} \cup 0..1
    /\ V14 \in {defaultInitValue} \cup Nat
    /\ V15 \in Nat

Init ==
    /\ V1 \in 0..1
    /\ V2 = [slot \in 0..1 |-> O1(0)]
    /\ V3 = [idx |-> V1, newdata |-> FALSE, busy |-> FALSE]
    /\ V4 = 0
    /\ V5 = [process \in {"reader", "writer"} |->
                 IF process = "reader" THEN "A1" ELSE "A8"]
    /\ V6 = defaultInitValue
    /\ V7 = defaultInitValue
    /\ V8 = defaultInitValue
    /\ V9 = defaultInitValue
    /\ V10 = defaultInitValue
    /\ V11 = 1
    /\ V12 = 0
    /\ V13 = defaultInitValue
    /\ V14 = defaultInitValue
    /\ V15 = 1

A1 ==
    /\ V5["reader"] = "A1"
    /\ IF V11 <= kTotalIterationsCount
       THEN /\ V8' = 0
            /\ V9' = O1(defaultInitValue)
            /\ V10' = FALSE
            /\ V11' = V11 + 1
            /\ V5' = [V5 EXCEPT !["reader"] = "A2"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V12, V13, V14, V15>>
       ELSE /\ V5' = [V5 EXCEPT !["reader"] = "Done"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12,
                            V13, V14, V15>>

A2 ==
    /\ V5["reader"] = "A2"
    /\ V6' = V3
    /\ V5' = [V5 EXCEPT !["reader"] = "A3"]
    /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

A3 ==
    /\ V5["reader"] = "A3"
    /\ V5' = [V5 EXCEPT !["reader"] = IF V6.newdata THEN "A4" ELSE "A6"]
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14,
                    V15>>

A4 ==
    /\ V5["reader"] = "A4"
    /\ V6' = [V6 EXCEPT !.busy = FALSE]
    /\ V7' = [idx |-> O2(V6.idx), newdata |-> FALSE, busy |-> FALSE]
    /\ V5' = [V5 EXCEPT !["reader"] = "A5"]
    /\ UNCHANGED <<V1, V2, V3, V4, V8, V9, V10, V11, V12, V13, V14, V15>>

A5 ==
    /\ V5["reader"] = "A5"
    /\ IF V3 = V6
       THEN /\ V3' = V7
            /\ V6' = V7
            /\ V10' = TRUE
            /\ V5' = [V5 EXCEPT !["reader"] = "A6"]
            /\ UNCHANGED <<V1, V2, V4, V7, V8, V9, V11, V12, V13, V14, V15>>
       ELSE /\ V6' = V3
            /\ V5' = [V5 EXCEPT !["reader"] = "A4"]
            /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13,
                            V14, V15>>

A6 ==
    /\ V5["reader"] = "A6"
    /\ IF V8 < kObjectSize
       THEN /\ Assert(O3(V2[O2(V6.idx)]), "The reader reads a torn object.")
            /\ V9' = [V9 EXCEPT ![V8] = V2[O2(V6.idx)][V8]]
            /\ V8' = V8 + 1
            /\ UNCHANGED <<V1, V2, V3, V4, V5, V6, V7, V10, V11, V12, V13,
                            V14, V15>>
       ELSE /\ V5' = [V5 EXCEPT !["reader"] = "A7"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12,
                            V13, V14, V15>>

A7 ==
    /\ V5["reader"] = "A7"
    /\ Assert(O3(V9), "The reader copied a torn object.")
    /\ IF V10
       THEN /\ Assert(\A cell \in 0..(kObjectSize - 1) : V9[cell] > V12,
                        "The reader accepted old data.")
            /\ V12' = V9[0]
       ELSE /\ UNCHANGED V12
    /\ V5' = [V5 EXCEPT !["reader"] = "A1"]
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V13, V14, V15>>

A8 ==
    /\ V5["writer"] = "A8"
    /\ IF V15 <= kTotalIterationsCount
       THEN /\ V14' = 0
            /\ V15' = V15 + 1
            /\ V5' = [V5 EXCEPT !["writer"] = "A9"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12,
                            V13>>
       ELSE /\ V5' = [V5 EXCEPT !["writer"] = "Done"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12,
                            V13, V14, V15>>

A9 ==
    /\ V5["writer"] = "A9"
    /\ V13' = V3.idx
    /\ V3' = [V3 EXCEPT !.busy = TRUE]
    /\ V5' = [V5 EXCEPT !["writer"] = "A10"]
    /\ UNCHANGED <<V1, V2, V4, V6, V7, V8, V9, V10, V11, V12, V14, V15>>

A10 ==
    /\ V5["writer"] = "A10"
    /\ IF V14 < kObjectSize
       THEN /\ V2' = [V2 EXCEPT ![V13][V14] = V4 + 1]
            /\ V14' = V14 + 1
            /\ UNCHANGED <<V1, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12,
                            V13, V15>>
       ELSE /\ V5' = [V5 EXCEPT !["writer"] = "A11"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12,
                            V13, V14, V15>>

A11 ==
    /\ V5["writer"] = "A11"
    /\ V3' = [V3 EXCEPT !.newdata = TRUE, !.busy = FALSE]
    /\ V4' = V4 + 1
    /\ V5' = [V5 EXCEPT !["writer"] = "A8"]
    /\ UNCHANGED <<V1, V2, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

O6 == A1 \/ A2 \/ A3 \/ A4 \/ A5 \/ A6 \/ A7

O7 == A8 \/ A9 \/ A10 \/ A11

A12 ==
    /\ V5["reader"] = "Done"
    /\ V5["writer"] = "Done"
    /\ UNCHANGED O4

Next == O6 \/ O7 \/ A12

Spec == Init /\ [][Next]_O4 /\ WF_O4(O6) /\ WF_O4(O7)

O8 == <> (V5["reader"] = "Done" /\ V5["writer"] = "Done")

=============================================================================
