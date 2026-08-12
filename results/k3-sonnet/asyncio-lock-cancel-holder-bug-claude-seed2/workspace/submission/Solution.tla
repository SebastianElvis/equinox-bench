---------------------------- MODULE Solution ----------------------------
(* Historical (buggy) Python asyncio.Lock model.                          *)
(*                                                                        *)
(* Each task in Tasks attempts to acquire the lock once and release it   *)
(* once, but may be canceled in any state, including while holding the   *)
(* lock.  Canceling the holder does not unlock the lock or wake a        *)
(* waiter, which is the historical bug this model documents.             *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    Tasks,
    running, acquired, waiting, wakeup, canceled, done,
    locked, unlocked

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

(* -------------------------------------------------------------------- *)
(* Helpers                                                               *)
(* -------------------------------------------------------------------- *)

\* Indices in the waiter sequence V3 whose task is not canceled.
NonCanceledIdx(seq, states) == {i \in 1..Len(seq) : states[seq[i]] # canceled}

\* Smallest element of a nonempty set of indices.
MinIdx(S) == CHOOSE i \in S : \A j \in S : i <= j

\* Remove every occurrence of task from seq.
RemoveTask(seq, task) == SelectSeq(seq, LAMBDA t : t # task)

(* -------------------------------------------------------------------- *)
(* Core operators (one per action)                                      *)
(* -------------------------------------------------------------------- *)

\* O1: a running task tries to acquire the lock immediately; if it
\* cannot, it becomes a waiter appended to the end of V3.
O1(task) ==
    /\ V2[task] = running
    /\ IF /\ ~ \E t \in Tasks : V2[t] = wakeup
          /\ V3 = <<>>
          /\ V1 = unlocked
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ V3' = V3
       ELSE /\ V1' = V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

\* O2: cancellation, the modeled fault. It has no precondition and may
\* strike a task in any state, overwriting it with canceled.
O2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ V1' = V1
    /\ V3' = V3

\* O3: termination stutter, enabled once every task is done or canceled.
O3 ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

\* O4: release. Unlocks the lock, marks the holder done, and (without
\* changing V3 itself) marks the first non-canceled waiter, if any, for
\* wakeup.
O4(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ LET NCI == NonCanceledIdx(V3, V2)
       IN IF NCI = {}
          THEN V2' = [V2 EXCEPT ![task] = done]
          ELSE LET idx == MinIdx(NCI)
               IN V2' = [V2 EXCEPT ![task] = done, ![V3[idx]] = wakeup]
    /\ V3' = V3

\* O5: a woken task locks the lock, becomes acquired, and removes
\* itself from the waiter sequence.
O5(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveTask(V3, task)

(* -------------------------------------------------------------------- *)
(* Observable actions                                                    *)
(* -------------------------------------------------------------------- *)

A1(task) == O1(task)
A2(task) == O2(task)
A3        == O3
A4(task) == O4(task)
A5(task) == O5(task)

(* -------------------------------------------------------------------- *)
(* Specification                                                         *)
(* -------------------------------------------------------------------- *)

Init ==
    /\ V1 = unlocked
    /\ V2 = [t \in Tasks |-> running]
    /\ V3 = <<>>

Next ==
    \/ \E t \in Tasks : A1(t) \/ A2(t) \/ A4(t) \/ A5(t)
    \/ A3

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks : WF_vars(A1(t)) /\ WF_vars(A4(t)) /\ WF_vars(A5(t))

(* -------------------------------------------------------------------- *)
(* Properties                                                            *)
(* -------------------------------------------------------------------- *)

TypeOK ==
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

MutualExclusion == Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

Termination == \A t \in Tasks : <>(V2[t] \in {done, canceled})

=============================================================================
