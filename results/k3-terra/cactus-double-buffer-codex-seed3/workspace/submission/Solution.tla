----------------------------- MODULE Solution -----------------------------
EXTENDS Integers, FiniteSets, TLC

CONSTANTS kTotalIterationsCount, kObjectSize, defaultInitValue

VARIABLES V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15

Reader == "reader"
Writer == "writer"

Slots == 0..1
Cells == 0..(kObjectSize - 1)
Control == [idx : Slots, newdata : BOOLEAN, busy : BOOLEAN]

\* Make an object with the same value in each cell.
O1(value) == [i \in Cells |-> value]

\* Return the slot that is not index.
O2(index) == IF index = 0 THEN 1 ELSE 0

\* An object is not torn when all its cells have one value.
O3(data) ==
  \A i \in Cells : \A j \in Cells : data[i] = data[j]

\* The full state tuple.
O4 == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* The generated type predicate.
O5 ==
  /\ V1 \in Slots
  /\ V2 \in [Slots -> [Cells -> Nat]]
  /\ V3 \in Control
  /\ V4 \in Nat
  /\ V5 \in [{Reader, Writer} ->
        {"A1", "A2", "A3", "A4", "A5", "A6", "A7",
         "A8", "A9", "A10", "A11", "Done"}]
  /\ V5[Reader] \in {"A1", "A2", "A3", "A4", "A5", "A6", "A7", "Done"}
  /\ V5[Writer] \in {"A8", "A9", "A10", "A11", "Done"}
  /\ V6 = defaultInitValue \/ V6 \in Control
  /\ V7 = defaultInitValue \/ V7 \in Control
  /\ V8 = defaultInitValue \/ V8 \in [Cells -> (Nat \cup {defaultInitValue})]
  /\ V9 \in Nat
  /\ V10 = defaultInitValue \/ V10 \in Nat
  /\ V11 = defaultInitValue \/ V11 \in BOOLEAN
  /\ V12 \in Nat
  /\ V13 = defaultInitValue \/ V13 \in Slots
  /\ V14 \in Nat
  /\ V15 = defaultInitValue \/ V15 \in Nat

Init ==
  /\ kTotalIterationsCount \in Nat
  /\ kObjectSize \in Nat \ {0}
  /\ V1 \in Slots
  /\ V2 = [slot \in Slots |-> O1(0)]
  /\ V3 = [idx |-> V1, newdata |-> FALSE, busy |-> FALSE]
  /\ V4 = 0
  /\ V5 = [process \in {Reader, Writer} |->
              IF process = Reader THEN "A1" ELSE "A8"]
  /\ V6 = defaultInitValue
  /\ V7 = defaultInitValue
  /\ V8 = defaultInitValue
  /\ V9 = 1
  /\ V10 = defaultInitValue
  /\ V11 = defaultInitValue
  /\ V12 = 0
  /\ V13 = defaultInitValue
  /\ V14 = 1
  /\ V15 = defaultInitValue

\* Start one reader iteration, or finish the reader loop.
A1 ==
  /\ V5[Reader] = "A1"
  /\ IF V9 <= kTotalIterationsCount
        THEN /\ V8' = O1(defaultInitValue)
             /\ V9' = V9 + 1
             /\ V10' = 0
             /\ V11' = FALSE
             /\ V5' = [V5 EXCEPT ![Reader] = "A2"]
        ELSE /\ V5' = [V5 EXCEPT ![Reader] = "Done"]
             /\ UNCHANGED <<V8, V9, V10, V11>>
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V12, V13, V14, V15>>

\* Load the control record.
A2 ==
  /\ V5[Reader] = "A2"
  /\ V6' = V3
  /\ V5' = [V5 EXCEPT ![Reader] = "A3"]
  /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Prepare a compare-and-swap only when new data is present.
A3 ==
  /\ V5[Reader] = "A3"
  /\ IF V6.newdata
        THEN /\ V6' = [V6 EXCEPT !.busy = FALSE]
             /\ V7' = [idx |-> O2(V6.idx), newdata |-> FALSE, busy |-> FALSE]
             /\ V5' = [V5 EXCEPT ![Reader] = "A4"]
        ELSE /\ V5' = [V5 EXCEPT ![Reader] = "A5"]
             /\ UNCHANGED <<V6, V7>>
  /\ UNCHANGED <<V1, V2, V3, V4, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Retry a failed compare-and-swap, or install the new control record.
A4 ==
  /\ V5[Reader] = "A4"
  /\ IF V3 # V6
        THEN /\ V6' = V3
             /\ V5' = [V5 EXCEPT ![Reader] = "A3"]
             /\ UNCHANGED <<V3, V7, V11>>
        ELSE /\ V3' = V7
             /\ V6' = V7
             /\ V11' = TRUE
             /\ V5' = [V5 EXCEPT ![Reader] = "A5"]
             /\ UNCHANGED V7
  /\ UNCHANGED <<V1, V2, V4, V8, V9, V10, V12, V13, V14, V15>>

\* Copy one cell from the reader slot.
A5 ==
  /\ V5[Reader] = "A5"
  /\ V10 < kObjectSize
  /\ Assert(O3(V2[O2(V6.idx)]), "The reader accesses a torn shared object")
  /\ V8' = [V8 EXCEPT ![V10] = V2[O2(V6.idx)][V10]]
  /\ V10' = V10 + 1
  /\ V5' = [V5 EXCEPT ![Reader] =
             IF V10 + 1 = kObjectSize THEN "A6" ELSE "A5"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V9, V11, V12, V13, V14, V15>>

\* Check that the copied object is complete.
A6 ==
  /\ V5[Reader] = "A6"
  /\ Assert(O3(V8), "The reader copied a torn object")
  /\ V5' = [V5 EXCEPT ![Reader] = "A7"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Accept a new value, then return to the reader loop head.
A7 ==
  /\ V5[Reader] = "A7"
  /\ Assert((~V11) \/ (\A cell \in Cells : V8[cell] > V12),
            "The reader accepted data that is not newer")
  /\ V12' = IF V11 THEN V8[0] ELSE V12
  /\ V5' = [V5 EXCEPT ![Reader] = "A1"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V13, V14, V15>>

\* Start one writer iteration, or finish the writer loop.
A8 ==
  /\ V5[Writer] = "A8"
  /\ IF V14 <= kTotalIterationsCount
        THEN /\ V14' = V14 + 1
             /\ V15' = 0
             /\ V5' = [V5 EXCEPT ![Writer] = "A9"]
        ELSE /\ V5' = [V5 EXCEPT ![Writer] = "Done"]
             /\ UNCHANGED <<V14, V15>>
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13>>

\* Reserve the selected writer slot.
A9 ==
  /\ V5[Writer] = "A9"
  /\ ~V3.busy
  /\ V13' = V3.idx
  /\ V3' = [V3 EXCEPT !.busy = TRUE]
  /\ V5' = [V5 EXCEPT ![Writer] = "A10"]
  /\ UNCHANGED <<V1, V2, V4, V6, V7, V8, V9, V10, V11, V12, V14, V15>>

\* Write one cell of the selected object.
A10 ==
  /\ V5[Writer] = "A10"
  /\ V15 < kObjectSize
  /\ V2' = [V2 EXCEPT ![V13][V15] = V4 + 1]
  /\ V15' = V15 + 1
  /\ V5' = [V5 EXCEPT ![Writer] =
             IF V15 + 1 = kObjectSize THEN "A11" ELSE "A10"]
  /\ UNCHANGED <<V1, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14>>

\* Publish the completed writer object.
A11 ==
  /\ V5[Writer] = "A11"
  /\ V15 = kObjectSize
  /\ V3' = [V3 EXCEPT !.busy = FALSE, !.newdata = TRUE]
  /\ V4' = V4 + 1
  /\ V5' = [V5 EXCEPT ![Writer] = "A8"]
  /\ UNCHANGED <<V1, V2, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* All reader labels.
O6 == A1 \/ A2 \/ A3 \/ A4 \/ A5 \/ A6 \/ A7

\* All writer labels.
O7 == A8 \/ A9 \/ A10 \/ A11

\* Explicit terminal stuttering.
A12 ==
  /\ V5[Reader] = "Done"
  /\ V5[Writer] = "Done"
  /\ UNCHANGED O4

Next == O6 \/ O7 \/ A12

Spec == Init /\ [][Next]_O4 /\ WF_O4(O6) /\ WF_O4(O7)

O8 == <>(V5[Reader] = "Done" /\ V5[Writer] = "Done")

=============================================================================
