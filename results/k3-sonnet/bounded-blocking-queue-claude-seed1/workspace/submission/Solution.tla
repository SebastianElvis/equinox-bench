---------------------------- MODULE Solution ----------------------------
(*
  A bounded FIFO queue shared by disjoint, nonempty thread sets
  `Producers` and `Consumers`.  `V1` is the queue (a sequence of producer
  identities) and `V2` is the set of blocked threads; a thread not in `V2`
  is running.  Threads communicate through atomic queue operations plus a
  condition-style wait set: a successful enqueue may wake at most one
  waiting consumer, and a successful dequeue may wake at most one waiting
  producer.  A running producer that cannot enqueue (buffer full) and a
  running consumer that cannot dequeue (buffer empty) instead join the
  wait set.
*)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Producers, Consumers, BufCapacity

ASSUME Producers \cap Consumers = {}
ASSUME Producers # {} /\ Consumers # {}
ASSUME BufCapacity \in Nat \ {0}

Threads == Producers \cup Consumers

VARIABLES V1, V2

vars == <<V1, V2>>

--------------------------------------------------------------------------
\* Safety shape of the state.

O2 == V1 \in Seq(Producers) /\ Len(V1) <= BufCapacity
        \* the queue is a bounded sequence of producer values

O3 == V2 \subseteq Threads
        \* the wait set only ever contains known threads

O4 == ~ (Producers \subseteq V2 /\ Consumers \subseteq V2)
        \* not all producers and consumers may be waiting simultaneously

--------------------------------------------------------------------------
\* Notification helper: at most one waiting thread whose identity lies in
\* `Others` is removed from the wait set; if none is waiting, the wait
\* set is unchanged.

O5(P) == V2 \cap P
        \* the currently waiting threads whose identity lies in P

O6(Others) ==
  IF O5(Others) = {}
  THEN V2' = V2
  ELSE \E w \in O5(Others) : V2' = V2 \ {w}

--------------------------------------------------------------------------
\* Buffer-full / buffer-empty predicates.

O7 == Len(V1) = BufCapacity
O8 == Len(V1) = 0

--------------------------------------------------------------------------
\* Core actions.  In Next a producer p always calls A2(p, p): the
\* enqueued data is the acting producer's own identity.

A2(t, d) ==
  /\ t \in Producers
  /\ t \notin V2
  /\ ~O7
  /\ V1' = Append(V1, d)
  /\ O6(Consumers)

A1(t) ==
  /\ t \in Consumers
  /\ t \notin V2
  /\ ~O8
  /\ V1' = Tail(V1)
  /\ O6(Producers)

O11(t) ==
  /\ t \notin V2
  /\ \/ (t \in Producers /\ O7)
     \/ (t \in Consumers /\ O8)
  /\ V2' = V2 \cup {t}
  /\ V1' = V1

--------------------------------------------------------------------------

Init == V1 = <<>> /\ V2 = {}

Next ==
  \/ \E p \in Producers : A2(p, p) \/ O11(p)
  \/ \E c \in Consumers : A1(c) \/ O11(c)

--------------------------------------------------------------------------
\* Fairness.  O9 weakly schedules every producer enqueue and every
\* consumer dequeue.  O10 strongly requires that, whenever a waiting
\* thread could be woken by repeated opposite-side activity, it
\* eventually is -- this is what rules out starvation despite the
\* nondeterministic choice made inside O6.

ReleaseProducer(w) == \E c \in Consumers : A1(c) /\ w \in V2 /\ w \notin V2'
ReleaseConsumer(w) == \E p \in Producers : A2(p, p) /\ w \in V2 /\ w \notin V2'

O9 ==
  /\ WF_vars(\E p \in Producers : A2(p, p))
  /\ WF_vars(\E c \in Consumers : A1(c))

O10 ==
  /\ \A w \in Producers : SF_vars(ReleaseProducer(w))
  /\ \A w \in Consumers : SF_vars(ReleaseConsumer(w))

O1 == Init /\ [][Next]_vars /\ O9 /\ O10

Spec == O1

--------------------------------------------------------------------------
\* Derived properties used only for model checking, not part of the
\* legacy observable API.

TypeOK == O2 /\ O3
NotAllWaiting == O4

ProducerRecurs == []<><<\E p \in Producers : A2(p, p)>>_vars
ConsumerRecurs == []<><<\E c \in Consumers : A1(c)>>_vars
NoPermanentBlocking == \A t \in Threads : [](t \in V2 => <>(t \notin V2))
AllOperationsRecur == ProducerRecurs /\ ConsumerRecurs /\ NoPermanentBlocking

===========================================================================
