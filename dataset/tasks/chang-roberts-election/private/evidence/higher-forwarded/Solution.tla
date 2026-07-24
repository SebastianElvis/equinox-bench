----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC
CONSTANTS N, Id1, Id2, Id3, Id4
Node == 1..N
IdOf(n) == CASE n = 1 -> Id1 [] n = 2 -> Id2 [] n = 3 -> Id3 [] n = 4 -> Id4
Id == [n \in Node |-> IdOf(n)]
IdSet == {Id[n] : n \in Node}
ASSUME /\ N \in {1,3,4}
       /\ {Id1,Id2,Id3,Id4} \subseteq Nat
       /\ Id \in Seq(Nat)
       /\ Len(Id) = N
       /\ \A m,n \in Node : m # n => Id[m] # Id[n]
Succ(n) == IF n = N THEN 1 ELSE n + 1

VARIABLES msgs, pc, initiator, state, candidateTag
vars == <<msgs, pc, initiator, state, candidateTag>>

Init ==
  /\ msgs = [n \in Node |-> {}]
  /\ initiator \in [Node -> BOOLEAN]
  /\ state = [n \in Node |-> IF initiator[n] THEN "cand" ELSE "lost"]
  /\ pc = [n \in Node |-> "Start"]
  /\ candidateTag = 0

Start(n) ==
  /\ n \in Node /\ pc[n] = "Start"
  /\ msgs' = IF initiator[n]
               THEN [msgs EXCEPT ![Succ(n)] = @ \cup {Id[n]}]
               ELSE msgs
  /\ pc' = [pc EXCEPT ![n] = "Receive"]
  /\ UNCHANGED <<initiator, state, candidateTag>>

Handle(n, id) ==
  /\ n \in Node /\ pc[n] = "Receive" /\ id \in msgs[n]
  /\ LET removed == [msgs EXCEPT ![n] = @ \ {id}]
     IN IF state[n] = "lost"
          THEN /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}]
               /\ UNCHANGED state
          ELSE IF id < Id[n]
            THEN /\ state' = [state EXCEPT ![n] = "lost"]
                 /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}]
            ELSE /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}]
                 /\ state' = IF id = Id[n]
                               THEN [state EXCEPT ![n] = "won"]
                               ELSE state
  /\ UNCHANGED <<pc, initiator, candidateTag>>

NodeStep(n) == Start(n) \/ \E id \in IdSet : Handle(n,id)
Next == \E n \in Node : NodeStep(n)
Spec == /\ Init /\ [][Next]_vars
        /\ \A n \in Node : WF_vars(NodeStep(n))

TypeOK ==
  /\ msgs \in [Node -> SUBSET IdSet]
  /\ pc \in [Node -> {"Start", "Receive"}]
  /\ initiator \in [Node -> BOOLEAN]
  /\ state \in [Node -> {"cand", "lost", "won"}]
  /\ candidateTag = 0

WinnerCorrect ==
  \A n \in Node : state[n] = "won" =>
    /\ initiator[n]
    /\ \A m \in Node \ {n} :
         /\ state[m] = "lost"
         /\ initiator[m] => Id[m] > Id[n]
AtMostOneWinner == Cardinality({n \in Node : state[n] = "won"}) <= 1
Safety == TypeOK /\ WinnerCorrect /\ AtMostOneWinner
Liveness == (\E n \in Node : state[n] = "cand") =>
              <>(\E n \in Node : state[n] = "won")
StateConstraint == TRUE
=============================================================================
