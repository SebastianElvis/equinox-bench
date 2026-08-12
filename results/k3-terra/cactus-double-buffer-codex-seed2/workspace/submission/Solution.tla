---------------- MODULE Solution ----------------
EXTENDS Integers, FiniteSets, TLC

CONSTANTS kTotalIterationsCount, kObjectSize, defaultInitValue

VARIABLES V1, V2, V3, V4, V5,
          V6, V7, V8, V9, V10, V11, V12,
          V13, V14, V15

Slots == {0, 1}
Cells == 0..(kObjectSize - 1)

Reader == "Reader"
Writer == "Writer"
Done == "Done"

O1(value) == [cell \in Cells |-> value]

O2(index) == IF index = 0 THEN 1 ELSE 0

O3(data) == \A left \in Cells : \A right \in Cells : data[left] = data[right]

O4 == <<V1, V2, V3, V4, V5,
        V6, V7, V8, V9, V10, V11, V12,
        V13, V14, V15>>

O5 == /\ V5[Reader] = Done
      /\ V5[Writer] = Done

Init ==
    /\ V1 \in Slots
    /\ V2 = [slot \in Slots |-> O1(0)]
    /\ V3 = [idx |-> V1, newdata |-> FALSE, busy |-> FALSE]
    /\ V4 = 0
    /\ V5 = [Reader |-> "A1", Writer |-> "A8"]
    /\ V6 = defaultInitValue
    /\ V7 = defaultInitValue
    /\ V8 = defaultInitValue
    /\ V9 = defaultInitValue
    /\ V10 = 1
    /\ V11 = defaultInitValue
    /\ V12 = 0
    /\ V13 = defaultInitValue
    /\ V14 = 1
    /\ V15 = defaultInitValue

A1 ==
    /\ V5[Reader] = "A1"
    /\ IF V10 <= kTotalIterationsCount
       THEN /\ V8' = O1(0)
            /\ V9' = FALSE
            /\ V10' = V10 + 1
            /\ V11' = 0
            /\ V5' = [V5 EXCEPT ![Reader] = "A2"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V12, V13, V14, V15>>
       ELSE /\ V5' = [V5 EXCEPT ![Reader] = Done]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                            V12, V13, V14, V15>>

A2 ==
    /\ V5[Reader] = "A2"
    /\ V6' = V3
    /\ V5' = [V5 EXCEPT ![Reader] =
                 (IF V3.newdata THEN "A3" ELSE "A5")]
    /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12,
                    V13, V14, V15>>

A3 ==
    /\ V5[Reader] = "A3"
    /\ V6.newdata
    /\ V6' = [V6 EXCEPT !.busy = FALSE]
    /\ V7' = [idx |-> O2(V6.idx), newdata |-> FALSE, busy |-> FALSE]
    /\ V5' = [V5 EXCEPT ![Reader] = "A4"]
    /\ UNCHANGED <<V1, V2, V3, V4, V8, V9, V10, V11, V12,
                    V13, V14, V15>>

A4 ==
    /\ V5[Reader] = "A4"
    /\ IF V3 # V6
       THEN /\ V6' = V3
            /\ V5' = [V5 EXCEPT ![Reader] = "A3"]
            /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12,
                            V13, V14, V15>>
       ELSE /\ V3' = V7
            /\ V6' = V7
            /\ V9' = TRUE
            /\ V5' = [V5 EXCEPT ![Reader] = "A5"]
            /\ UNCHANGED <<V1, V2, V4, V7, V8, V10, V11, V12,
                            V13, V14, V15>>

A5 ==
    /\ V5[Reader] = "A5"
    /\ IF V11 < kObjectSize
       THEN /\ Assert(O3(V2[O2(V6.idx)]), "The shared object is torn.")
            /\ V8' = [V8 EXCEPT ![V11] = V2[O2(V6.idx)][V11]]
            /\ V11' = V11 + 1
            /\ UNCHANGED <<V1, V2, V3, V4, V5, V6, V7, V9, V10, V12,
                            V13, V14, V15>>
       ELSE /\ V5' = [V5 EXCEPT ![Reader] = "A6"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                            V12, V13, V14, V15>>

A6 ==
    /\ V5[Reader] = "A6"
    /\ Assert(O3(V8), "The local object is torn.")
    /\ V5' = [V5 EXCEPT ![Reader] =
                 (IF V9 THEN "A7" ELSE "A1")]
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                    V12, V13, V14, V15>>

A7 ==
    /\ V5[Reader] = "A7"
    /\ V9
    /\ Assert(\A cell \in Cells : V8[cell] > V12,
              "The reader accepted data that is not newer.")
    /\ V12' = V8[0]
    /\ V5' = [V5 EXCEPT ![Reader] = "A1"]
    /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                    V13, V14, V15>>

A8 ==
    /\ V5[Writer] = "A8"
    /\ IF V14 <= kTotalIterationsCount
       THEN /\ V14' = V14 + 1
            /\ V15' = 0
            /\ V5' = [V5 EXCEPT ![Writer] = "A9"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                            V12, V13>>
       ELSE /\ V5' = [V5 EXCEPT ![Writer] = Done]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                            V12, V13, V14, V15>>

A9 ==
    /\ V5[Writer] = "A9"
    /\ V13' = V3.idx
    /\ V3' = [V3 EXCEPT !.busy = TRUE]
    /\ V5' = [V5 EXCEPT ![Writer] = "A10"]
    /\ UNCHANGED <<V1, V2, V4, V6, V7, V8, V9, V10, V11, V12,
                    V14, V15>>

A10 ==
    /\ V5[Writer] = "A10"
    /\ IF V15 < kObjectSize
       THEN /\ V2' = [V2 EXCEPT ![V13][V15] = V4 + 1]
            /\ V15' = V15 + 1
            /\ UNCHANGED <<V1, V3, V4, V5, V6, V7, V8, V9, V10, V11,
                            V12, V13, V14>>
       ELSE /\ V5' = [V5 EXCEPT ![Writer] = "A11"]
            /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11,
                            V12, V13, V14, V15>>

A11 ==
    /\ V5[Writer] = "A11"
    /\ V3' = [V3 EXCEPT !.busy = FALSE, !.newdata = TRUE]
    /\ V4' = V4 + 1
    /\ V5' = [V5 EXCEPT ![Writer] = "A8"]
    /\ UNCHANGED <<V1, V2, V6, V7, V8, V9, V10, V11, V12,
                    V13, V14, V15>>

A12 ==
    /\ O5
    /\ UNCHANGED O4

O6 == A1 \/ A2 \/ A3 \/ A4 \/ A5 \/ A6 \/ A7

O7 == A8 \/ A9 \/ A10 \/ A11

Next == O6 \/ O7 \/ A12

Spec == Init /\ [][Next]_O4 /\ WF_O4(O6) /\ WF_O4(O7)

O8 == <>O5

====
