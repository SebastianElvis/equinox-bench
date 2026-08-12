---------------------------- MODULE Solution ----------------------------
(* Bounded FIFO queue shared by disjoint, nonempty Producers and Consumers *)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Producers, Consumers, BufCapacity

ASSUME /\ Producers \cap Consumers = {}
       /\ Producers # {}
       /\ Consumers # {}
       /\ BufCapacity \in Nat \ {0}

VARIABLES V1, V2

Vars == <<V1, V2>>

AllThreads == Producers \cup Consumers

(* ---------------------------------------------------------------- *)
(* Guard predicates and running-thread selectors                    *)
(* ---------------------------------------------------------------- *)

O2 == Len(V1) < BufCapacity                    \* buffer has free room
O3 == Len(V1) > 0                              \* buffer holds an item

O5(P) == P \ V2                                \* threads of P that are running

(* ---------------------------------------------------------------- *)
(* Notification helper: at most one eligible waiter is released      *)
(* ---------------------------------------------------------------- *)

O6(Others) == IF Others = {}
              THEN V2' = V2
              ELSE \E w \in Others : V2' = V2 \ {w}

(* A running thread that cannot proceed joins the waiting set V2 *)
O11(t) == /\ t \notin V2
          /\ V2' = V2 \cup {t}
          /\ V1' = V1

(* A running producer t enqueues data d and may wake one waiting consumer *)
A2(t, d) == /\ t \notin V2
            /\ Len(V1) < BufCapacity
            /\ V1' = Append(V1, d)
            /\ O6(V2 \cap Consumers)

(* A running consumer t removes the head and may wake one waiting producer *)
A1(t) == /\ t \notin V2
         /\ V1 # <<>>
         /\ V1' = Tail(V1)
         /\ O6(V2 \cap Producers)

(* ---------------------------------------------------------------- *)
(* Per-role composite steps                                          *)
(* ---------------------------------------------------------------- *)

O4  == \E p \in O5(Producers) : O2 /\ A2(p, p)     \* some producer enqueues
O7  == \E p \in O5(Producers) : ~O2 /\ O11(p)      \* some producer blocks
O8  == \E c \in O5(Consumers) : O3 /\ A1(c)        \* some consumer dequeues
O9  == \E c \in O5(Consumers) : ~O3 /\ O11(c)      \* some consumer blocks

O10 == O4 \/ O7 \/ O8 \/ O9

Init == /\ V1 = <<>>
        /\ V2 = {}

Next == O10

(* ---------------------------------------------------------------- *)
(* Auxiliary actions that pin down exactly which waiter is woken,   *)
(* used only to state per-thread strong fairness (no starvation).  *)
(* Each is a restriction of the nondeterministic choice inside O6. *)
(* ---------------------------------------------------------------- *)

NotifyConsumer(w) == \E t \in Producers :
                        /\ t \notin V2
                        /\ Len(V1) < BufCapacity
                        /\ V1' = Append(V1, t)
                        /\ w \in (V2 \cap Consumers)
                        /\ V2' = V2 \ {w}

NotifyProducer(w) == \E c \in Consumers :
                        /\ c \notin V2
                        /\ V1 # <<>>
                        /\ V1' = Tail(V1)
                        /\ w \in (V2 \cap Producers)
                        /\ V2' = V2 \ {w}

O1 == /\ Init
      /\ [][Next]_Vars
      /\ \A p \in Producers : WF_Vars(A2(p, p))
      /\ \A c \in Consumers : WF_Vars(A1(c))
      /\ \A w \in Consumers : SF_Vars(NotifyConsumer(w))
      /\ \A w \in Producers : SF_Vars(NotifyProducer(w))

Spec == O1

(* ---------------------------------------------------------------- *)
(* Properties                                                        *)
(* ---------------------------------------------------------------- *)

TypeOK == /\ V1 \in Seq(Producers)
          /\ Len(V1) <= BufCapacity
          /\ V2 \subseteq AllThreads

NotAllWaiting == ~ (Producers \subseteq V2 /\ Consumers \subseteq V2)

\* Every blocked thread is eventually notified: no thread waits forever.
NotifyProgress == \A t \in AllThreads : (t \in V2) ~> (t \notin V2)

\* Enqueue and dequeue operations keep recurring (the buffer is never stuck).
EnqueueRecurs == []<> <<\E p \in Producers : A2(p, p)>>_Vars
DequeueRecurs == []<> <<\E c \in Consumers : A1(c)>>_Vars

=============================================================================
