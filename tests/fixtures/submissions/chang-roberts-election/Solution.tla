----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANT N

Node == 1..N
Id == [n \in Node |-> n]
IdSet == {Id[n] : n \in Node}

ASSUME N \in Nat /\ N > 0

Succ(n) == IF n = N THEN 1 ELSE n + 1

VARIABLES msgs, pc, initiator, state, candidateTag

vars == <<msgs, pc, initiator, state, candidateTag>>

Init ==
  /\ msgs = [n \in Node |-> {}]
  /\ initiator \in [Node -> BOOLEAN]
  /\ state = [n \in Node |-> IF initiator[n] THEN "cand" ELSE "lost"]
  /\ pc = [n \in Node |-> "n0"]
  /\ candidateTag = 0

Start(n) ==
  /\ n \in Node
  /\ pc[n] = "n0"
  /\ msgs' = IF initiator[n]
               THEN [msgs EXCEPT ![Succ(n)] = @ \cup {Id[n]}]
               ELSE msgs
  /\ pc' = [pc EXCEPT ![n] = "n1"]
  /\ UNCHANGED <<initiator, state, candidateTag>>

Handle(n) ==
  /\ n \in Node
  /\ pc[n] = "n1"
  /\ \E id \in msgs[n]:
       LET removed == [msgs EXCEPT ![n] = @ \ {id}]
       IN IF state[n] = "lost"
            THEN /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}]
                 /\ UNCHANGED state
            ELSE IF id < Id[n]
              THEN /\ state' = [state EXCEPT ![n] = "lost"]
                   /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}]
              ELSE /\ msgs' = removed
                   /\ state' = IF id = Id[n]
                                 THEN [state EXCEPT ![n] = "won"]
                                 ELSE state
  /\ UNCHANGED <<pc, initiator, candidateTag>>

NodeStep(n) == Start(n) \/ Handle(n)

Next == \E n \in Node : NodeStep(n)

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A n \in Node : WF_vars(NodeStep(n))

TypeOK ==
  /\ msgs \in [Node -> SUBSET IdSet]
  /\ pc \in [Node -> {"n0", "n1", "Done"}]
  /\ initiator \in [Node -> BOOLEAN]
  /\ state \in [Node -> {"cand", "lost", "won"}]
  /\ candidateTag = 0

WinnerCorrect ==
  \A n \in Node : state[n] = "won" =>
    /\ initiator[n]
    /\ \A m \in Node \ {n} :
         /\ state[m] = "lost"
         /\ initiator[m] => Id[m] > Id[n]

Safety == WinnerCorrect

Liveness ==
  (\E n \in Node : state[n] = "cand") =>
    <>(\E n \in Node : state[n] = "won")

=============================================================================