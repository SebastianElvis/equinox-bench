---------------------------- MODULE Solution ----------------------------
(* Single-reader/single-writer double buffer.                             *)
(* Two slots hold fixed-size objects; a shared control record selects the *)
(* writer's slot and records new-data / busy flags.  The reader is        *)
(* lock-free (CAS retry loop), the writer is wait-free.  Copies happen    *)
(* one cell at a time so torn reads would be observable if the protocol   *)
(* were unsafe.                                                           *)

EXTENDS Naturals, TLC

CONSTANTS kTotalIterationsCount, kObjectSize, defaultInitValue

VARIABLES
  V1, V2, V3, V4, V5,
  V6, V7, V8, V9, V10, V11, V12,
  V13, V14, V15

(* ---------------------------------------------------------------- *)
(* Helpers                                                          *)
(* ---------------------------------------------------------------- *)

\* O1(value): an object of kObjectSize cells, every cell equal to value.
O1(value) == [i \in 1..kObjectSize |-> value]

\* O2(index): the other of the two slot indices {0,1}.
O2(index) == 1 - index

\* O3(data): TRUE exactly when every cell of the object holds the same
\* value, i.e. the object is not torn.
O3(data) == \A i, j \in 1..kObjectSize : data[i] = data[j]

\* O4: the process-control set.
O4 == {"Reader"} \cup {"Writer"}

\* O5: the tuple of all state variables.
O5 == << V1, V2, V3, V4, V5,
         V6, V7, V8, V9, V10, V11, V12,
         V13, V14, V15 >>

(* ---------------------------------------------------------------- *)
(* Initial state                                                    *)
(* ---------------------------------------------------------------- *)

Init ==
  /\ V1 \in {0, 1}
  /\ V2 = [s \in {0, 1} |-> O1(0)]
  /\ V3 = [idx |-> V1, newdata |-> FALSE, busy |-> FALSE]
  /\ V4 = 0
  /\ V5 = [self \in O4 |-> IF self = "Reader" THEN "A1" ELSE "A8"]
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

(* ---------------------------------------------------------------- *)
(* Reader                                                           *)
(* ---------------------------------------------------------------- *)

\* Start of a reader iteration: reset cell index / local object / new-data
\* observation, advance the outer-loop counter, unless the loop is over.
A1 ==
  /\ V5["Reader"] = "A1"
  /\ IF V11 <= kTotalIterationsCount
       THEN /\ V8' = 0
            /\ V9' = O1(defaultInitValue)
            /\ V10' = FALSE
            /\ V11' = V11 + 1
            /\ V5' = [V5 EXCEPT !["Reader"] = "A2"]
       ELSE /\ UNCHANGED << V8, V9, V10, V11 >>
            /\ V5' = [V5 EXCEPT !["Reader"] = "Done"]
  /\ UNCHANGED << V1, V2, V3, V4, V6, V7, V12, V13, V14, V15 >>

\* Load the shared control record into V6.
A2 ==
  /\ V5["Reader"] = "A2"
  /\ V6' = V3
  /\ V5' = [V5 EXCEPT !["Reader"] = IF V3.newdata THEN "A3" ELSE "A6"]
  /\ UNCHANGED << V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15 >>

\* Prepare a compare-and-swap: clear the local (expected) busy field.
A3 ==
  /\ V5["Reader"] = "A3"
  /\ V6' = [V6 EXCEPT !.busy = FALSE]
  /\ V5' = [V5 EXCEPT !["Reader"] = "A4"]
  /\ UNCHANGED << V1, V2, V3, V4, V7, V8, V9, V10, V11, V12, V13, V14, V15 >>

\* Build the candidate control value: flip the slot index, clear both flags.
A4 ==
  /\ V5["Reader"] = "A4"
  /\ V7' = [idx |-> O2(V6.idx), newdata |-> FALSE, busy |-> FALSE]
  /\ V5' = [V5 EXCEPT !["Reader"] = "A5"]
  /\ UNCHANGED << V1, V2, V3, V4, V6, V8, V9, V10, V11, V12, V13, V14, V15 >>

\* Attempt the CAS: retry on mismatch, otherwise install the candidate.
A5 ==
  /\ V5["Reader"] = "A5"
  /\ IF V3 # V6
       THEN /\ V6' = V3
            /\ V5' = [V5 EXCEPT !["Reader"] = "A3"]
            /\ UNCHANGED << V3, V7, V10 >>
       ELSE /\ V3' = V7
            /\ V6' = V7
            /\ V10' = TRUE
            /\ V5' = [V5 EXCEPT !["Reader"] = "A6"]
            /\ UNCHANGED << V7 >>
  /\ UNCHANGED << V1, V2, V4, V8, V9, V11, V12, V13, V14, V15 >>

\* Copy the slot opposite V6.idx one cell at a time.
A6 ==
  /\ V5["Reader"] = "A6"
  /\ IF V8 < kObjectSize
       THEN /\ Assert(O3(V2[O2(V6.idx)]), "shared slot torn during read")
            /\ V9' = [V9 EXCEPT ![V8 + 1] = V2[O2(V6.idx)][V8 + 1]]
            /\ V8' = V8 + 1
            /\ V5' = [V5 EXCEPT !["Reader"] = "A6"]
       ELSE /\ UNCHANGED << V8, V9 >>
            /\ V5' = [V5 EXCEPT !["Reader"] = "A7"]
  /\ UNCHANGED << V1, V2, V3, V4, V6, V7, V10, V11, V12, V13, V14, V15 >>

\* After the copy: check the local object is not torn, and if new data was
\* obtained, every cell must be newer than the previous maximum.
A7 ==
  /\ V5["Reader"] = "A7"
  /\ Assert(O3(V9), "local object torn after copy")
  /\ Assert(V10 => \A i \in 1..kObjectSize : V9[i] > V12,
            "copied value not newer than previous maximum")
  /\ V12' = IF V10 THEN V9[1] ELSE V12
  /\ V5' = [V5 EXCEPT !["Reader"] = "A1"]
  /\ UNCHANGED << V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V13, V14, V15 >>

O6 == A1 \/ A2 \/ A3 \/ A4 \/ A5 \/ A6 \/ A7

(* ---------------------------------------------------------------- *)
(* Writer                                                           *)
(* ---------------------------------------------------------------- *)

\* Start of a writer iteration: advance the outer-loop counter, reset the
\* cell index, unless the loop is over.
A8 ==
  /\ V5["Writer"] = "A8"
  /\ IF V14 <= kTotalIterationsCount
       THEN /\ V14' = V14 + 1
            /\ V15' = 0
            /\ V5' = [V5 EXCEPT !["Writer"] = "A9"]
       ELSE /\ UNCHANGED << V14, V15 >>
            /\ V5' = [V5 EXCEPT !["Writer"] = "Done"]
  /\ UNCHANGED << V1, V2, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13 >>

\* Load the selected slot index and mark the shared record busy.
A9 ==
  /\ V5["Writer"] = "A9"
  /\ V13' = V3.idx
  /\ V3' = [V3 EXCEPT !.busy = TRUE]
  /\ V5' = [V5 EXCEPT !["Writer"] = "A10"]
  /\ UNCHANGED << V1, V2, V4, V6, V7, V8, V9, V10, V11, V12, V14, V15 >>

\* Write the selected slot one cell at a time; every cell gets V4 + 1.
A10 ==
  /\ V5["Writer"] = "A10"
  /\ IF V15 < kObjectSize
       THEN /\ V2' = [V2 EXCEPT ![V13][V15 + 1] = V4 + 1]
            /\ V15' = V15 + 1
            /\ V5' = [V5 EXCEPT !["Writer"] = "A10"]
       ELSE /\ UNCHANGED << V2, V15 >>
            /\ V5' = [V5 EXCEPT !["Writer"] = "A11"]
  /\ UNCHANGED << V1, V3, V4, V6, V7, V8, V9, V10, V11, V12, V13, V14 >>

\* Clear busy, set new-data, and record the new last-complete value.
A11 ==
  /\ V5["Writer"] = "A11"
  /\ V3' = [V3 EXCEPT !.busy = FALSE, !.newdata = TRUE]
  /\ V4' = V4 + 1
  /\ V5' = [V5 EXCEPT !["Writer"] = "A8"]
  /\ UNCHANGED << V1, V2, V6, V7, V8, V9, V10, V11, V12, V13, V14, V15 >>

O7 == A8 \/ A9 \/ A10 \/ A11

(* ---------------------------------------------------------------- *)
(* Termination stutter and overall next-state relation               *)
(* ---------------------------------------------------------------- *)

A12 ==
  /\ V5["Reader"] = "Done"
  /\ V5["Writer"] = "Done"
  /\ UNCHANGED O5

Next == O6 \/ O7 \/ A12

Spec == Init /\ [][Next]_O5 /\ WF_O5(O6) /\ WF_O5(O7)

\* Both processes eventually reach their done control state.
O8 == <>(V5["Reader"] = "Done" /\ V5["Writer"] = "Done")

=============================================================================
