---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* A bounded FIFO queue shared by disjoint, nonempty sets of Producers and *)
(* Consumers with positive capacity BufCapacity.  Producers enqueue their  *)
(* own identity as data; consumers dequeue the oldest value.  Threads that *)
(* cannot make progress join the waiting set V2 (a condition-variable      *)
(* style block); a successful opposite-side operation may wake exactly    *)
(* one nondeterministically chosen waiter of the appropriate role.        *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Producers, Consumers, BufCapacity

VARIABLES V1, V2

ASSUME
    /\ Producers \cap Consumers = {}
    /\ Producers # {}
    /\ Consumers # {}
    /\ BufCapacity \in Nat
    /\ BufCapacity > 0

Threads == Producers \cup Consumers

vars == <<V1, V2>>

----------------------------------------------------------------------------
(* Type correctness: the queue is a bounded sequence of producer values   *)
(* and the waiting set contains only known threads.                       *)
O2 == /\ V1 \in Seq(Producers)
      /\ Len(V1) <= BufCapacity
      /\ V2 \subseteq Threads

(* Safety: producers and consumers can never all be waiting at once,      *)
(* since the buffer cannot be simultaneously full and empty.              *)
O3 == V2 # Threads

(* Helper: the producers that are currently running (not blocked).       *)
O4 == {p \in Producers : p \notin V2}

(* Pick one arbitrary waiting thread of role-set P and remove it from V2. *)
O5(P) == \E t \in (V2 \cap P) : V2' = V2 \ {t}

(* Notify at most one waiting thread from Others; do nothing if none      *)
(* is eligible.  Used by a successful enqueue (Others = Consumers) and    *)
(* by a successful dequeue (Others = Producers).                         *)
O6(Others) == IF V2 \cap Others = {} THEN V2' = V2 ELSE O5(Others)

(* The buffer never exceeds its capacity. *)
O7 == Len(V1) <= BufCapacity

(* The capacity is positive, as required of the model. *)
O8 == BufCapacity > 0

----------------------------------------------------------------------------
Init == /\ V1 = <<>>
        /\ V2 = {}

(* A running consumer t removes the head of the queue when it is         *)
(* nonempty, possibly waking a waiting producer.                          *)
A1(t) == /\ t \in Consumers
         /\ t \notin V2
         /\ V1 # <<>>
         /\ V1' = Tail(V1)
         /\ O6(Producers)

(* A running producer t enqueues data d when the buffer is not full,     *)
(* possibly waking a waiting consumer.                                    *)
A2(t, d) == /\ t \in Producers
            /\ t \notin V2
            /\ Len(V1) < BufCapacity
            /\ V1' = Append(V1, d)
            /\ O6(Consumers)

(* A running thread that cannot make progress joins the waiting set:     *)
(* a producer blocks when the buffer is full, a consumer blocks when it   *)
(* is empty.                                                               *)
O11(t) == /\ t \notin V2
          /\ \/ (t \in Producers /\ Len(V1) = BufCapacity)
             \/ (t \in Consumers /\ V1 = <<>>)
          /\ V2' = V2 \cup {t}
          /\ UNCHANGED V1

Next == \/ \E p \in Producers : A2(p, p) \/ O11(p)
        \/ \E c \in Consumers : A1(c) \/ O11(c)

----------------------------------------------------------------------------
(* Starvation freedom: a producer (resp. consumer) that blocks is always  *)
(* eventually notified and leaves the waiting set again, so no thread     *)
(* waits forever despite the nondeterministic choice of whom to notify.   *)
O9  == \A p \in Producers : (p \in V2) ~> (p \notin V2)
O10 == \A c \in Consumers : (c \in V2) ~> (c \notin V2)

(* The top-level specification: O1 weakly fairly schedules each          *)
(* producer's enqueue and each consumer's dequeue, and strongly fairly    *)
(* requires that a specific waiting thread eventually be the one that a   *)
(* repeated opposite-side operation notifies, ruling out starvation       *)
(* despite the nondeterministic choice of waiter to wake.                 *)
O1 == /\ Init
      /\ [][Next]_vars
      /\ \A p \in Producers : WF_vars(A2(p, p))
      /\ \A c \in Consumers : WF_vars(A1(c))
      /\ \A p \in Producers :
             SF_vars(\E c \in Consumers : A1(c) /\ p \in V2 /\ p \notin V2')
      /\ \A c \in Consumers :
             SF_vars(\E p \in Producers : A2(p, p) /\ c \in V2 /\ c \notin V2')

Spec == O1

============================================================================
