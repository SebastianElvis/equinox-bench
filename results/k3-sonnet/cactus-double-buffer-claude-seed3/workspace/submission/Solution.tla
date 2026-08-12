---------------------------- MODULE Solution ----------------------------
(* Wait-free writer / lock-free reader double buffer. *)
EXTENDS Naturals, TLC

CONSTANTS kTotalIterationsCount, kObjectSize, defaultInitValue

VARIABLES V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15

vars == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

ReaderId == "Reader"
WriterId == "Writer"
Procs == {ReaderId, WriterId}
SlotIndices == {0, 1}

----------------------------------------------------------------------------
(* Helpers *)

O1(value) == [c \in 1..kObjectSize |-> value]

O2(index) == 1 - index

O3(data) == \A c1, c2 \in 1..kObjectSize : data[c1] = data[c2]

O4 == V5[ReaderId] = "Done"

O5 == V5[WriterId] = "Done"

----------------------------------------------------------------------------
(* Initialisation *)

Init ==
  /\ V1 \in SlotIndices
  /\ V2 = [i \in SlotIndices |-> O1(0)]
  /\ V3 = [idx |-> V1, newdata |-> FALSE, busy |-> FALSE]
  /\ V4 = 0
  /\ V5 = [p \in Procs |-> IF p = ReaderId THEN "A1" ELSE "A8"]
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

----------------------------------------------------------------------------
(* Reader actions *)

\* Start of a reader iteration: reset per-iteration locals, or finish.
A1 ==
  /\ V5[ReaderId] = "A1"
  /\ \/ /\ V11 <= kTotalIterationsCount
        /\ V8' = 0
        /\ V9' = O1(0)
        /\ V10' = FALSE
        /\ V11' = V11 + 1
        /\ V5' = [V5 EXCEPT ![ReaderId] = "A2"]
        /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V12, V13, V14, V15>>
     \/ /\ V11 > kTotalIterationsCount
        /\ V5' = [V5 EXCEPT ![ReaderId] = "Done"]
        /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Load the shared control record.
A2 ==
  /\ V5[ReaderId] = "A2"
  /\ V6' = V3
  /\ V5' = [V5 EXCEPT ![ReaderId] = IF V3.newdata THEN "A3" ELSE "A5"]
  /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Prepare the compare-and-swap: clear local busy, build the new record.
A3 ==
  /\ V5[ReaderId] = "A3"
  /\ V6' = [V6 EXCEPT !.busy = FALSE]
  /\ V7' = [idx |-> O2(V6.idx), newdata |-> FALSE, busy |-> FALSE]
  /\ V5' = [V5 EXCEPT ![ReaderId] = "A4"]
  /\ UNCHANGED <<V1, V2, V3, V4, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Compare shared record with the prepared value; retry or install.
A4 ==
  /\ V5[ReaderId] = "A4"
  /\ \/ /\ V3 # V6
        /\ V6' = V3
        /\ V5' = [V5 EXCEPT ![ReaderId] = "A3"]
        /\ UNCHANGED <<V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15>>
     \/ /\ V3 = V6
        /\ V3' = V7
        /\ V6' = V7
        /\ V10' = TRUE
        /\ V5' = [V5 EXCEPT ![ReaderId] = "A5"]
        /\ UNCHANGED <<V1, V2, V4, V7, V8, V9, V11, V12, V13, V14, V15>>

\* Enter the cell-by-cell read loop.
A5 ==
  /\ V5[ReaderId] = "A5"
  /\ V5' = [V5 EXCEPT ![ReaderId] = "A6"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Copy one cell from the slot opposite V6.idx.
A6 ==
  /\ V5[ReaderId] = "A6"
  /\ LET readSlot == O2(V6.idx)
         cell == V8 + 1
     IN
       /\ Assert(O3(V2[readSlot]), "A6: shared slot torn before cell read")
       /\ V9' = [V9 EXCEPT ![cell] = V2[readSlot][cell]]
       /\ V8' = V8 + 1
       /\ V5' = [V5 EXCEPT ![ReaderId] = IF V8 + 1 < kObjectSize THEN "A6" ELSE "A7"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V10, V11, V12, V13, V14, V15>>

\* Finish the copy: check for tearing and freshness, update the max.
A7 ==
  /\ V5[ReaderId] = "A7"
  /\ Assert(O3(V9), "A7: local object torn")
  /\ \/ /\ V10
        /\ Assert(\A c \in 1..kObjectSize : V9[c] > V12,
                  "A7: copied value not fresher than previous maximum")
        /\ V12' = V9[1]
     \/ /\ ~V10
        /\ V12' = V12
  /\ V5' = [V5 EXCEPT ![ReaderId] = "A1"]
  /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V13, V14, V15>>

O6 == A1 \/ A2 \/ A3 \/ A4 \/ A5 \/ A6 \/ A7

----------------------------------------------------------------------------
(* Writer actions *)

\* Start of a writer iteration: advance the outer loop, reset cell index; or finish.
A8 ==
  /\ V5[WriterId] = "A8"
  /\ \/ /\ V15 <= kTotalIterationsCount
        /\ V14' = 0
        /\ V15' = V15 + 1
        /\ V5' = [V5 EXCEPT ![WriterId] = "A9"]
        /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13>>
     \/ /\ V15 > kTotalIterationsCount
        /\ V5' = [V5 EXCEPT ![WriterId] = "Done"]
        /\ UNCHANGED <<V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

\* Load the selected slot and mark the shared record busy.
A9 ==
  /\ V5[WriterId] = "A9"
  /\ V13' = V3.idx
  /\ V3' = [V3 EXCEPT !.busy = TRUE]
  /\ V5' = [V5 EXCEPT ![WriterId] = "A10"]
  /\ UNCHANGED <<V1, V2, V4, V6, V7, V8, V9, V10, V11, V12, V14, V15>>

\* Write one cell at a time into the selected slot.
A10 ==
  /\ V5[WriterId] = "A10"
  /\ LET cell == V14 + 1
     IN
       /\ V2' = [V2 EXCEPT ![V13][cell] = V4 + 1]
       /\ V14' = V14 + 1
       /\ V5' = [V5 EXCEPT ![WriterId] = IF V14 + 1 < kObjectSize THEN "A10" ELSE "A11"]
  /\ UNCHANGED <<V1, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V15>>

\* Finish the object: clear busy, publish new data, advance the maximum.
A11 ==
  /\ V5[WriterId] = "A11"
  /\ V3' = [V3 EXCEPT !.busy = FALSE, !.newdata = TRUE]
  /\ V4' = V4 + 1
  /\ V5' = [V5 EXCEPT ![WriterId] = "A8"]
  /\ UNCHANGED <<V1, V2, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15>>

O7 == A8 \/ A9 \/ A10 \/ A11

----------------------------------------------------------------------------
(* Terminal action *)

A12 ==
  /\ O4
  /\ O5
  /\ UNCHANGED vars

Next == O6 \/ O7 \/ A12

Spec == Init /\ [][Next]_vars /\ WF_vars(O6) /\ WF_vars(O7)

O8 == <>(O4 /\ O5)

=============================================================================
