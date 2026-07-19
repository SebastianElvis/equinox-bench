----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC
CONSTANTS N, Id1, Id2, Id3, Id4
Node == 1..N
IdOf(n) == CASE n = 1 -> Id1 [] n = 2 -> Id2 [] n = 3 -> Id3 [] n = 4 -> Id4
Id == [n \in Node |-> IdOf(n)]
IdSet == {Id[n] : n \in Node}
ASSUME /\ N \in {1,3,4} /\ {Id1,Id2,Id3,Id4} \subseteq Nat
       /\ Id \in Seq(Nat) /\ Len(Id) = N
       /\ \A m,n \in Node : m # n => Id[m] # Id[n]
Succ(n) == IF n = N THEN 1 ELSE n + 1

(* --algorithm ChangRoberts {
variable msgs = [n \in Node |-> {}], candidateTag = 0;
fair process (node \in Node)
  variables initiator \in BOOLEAN,
            state = IF initiator THEN "cand" ELSE "lost";
{
Start:
  if (initiator) { msgs[Succ(self)] := @ \cup {Id[self]}; };
Receive:
  while (TRUE) {
    with (id \in msgs[self],
          removed = [msgs EXCEPT ![self] = @ \ {id}]) {
      if (state = "lost") {
        msgs := [removed EXCEPT ![Succ(self)] = @ \cup {id}];
      } else if (id < Id[self]) {
        state := "lost";
        msgs := [removed EXCEPT ![Succ(self)] = @ \cup {id}];
      } else {
        msgs := removed;
        if (id = Id[self]) { state := "won"; };
      };
    };
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES msgs, candidateTag, pc, initiator, state

vars == << msgs, candidateTag, pc, initiator, state >>

ProcSet == (Node)

Init == (* Global variables *)
        /\ msgs = [n \in Node |-> {}]
        /\ candidateTag = 0
        (* Process node *)
        /\ initiator \in [Node -> BOOLEAN]
        /\ state = [self \in Node |-> IF initiator[self] THEN "cand" ELSE "lost"]
        /\ pc = [self \in ProcSet |-> "Start"]

Start(self) == /\ pc[self] = "Start"
               /\ IF initiator[self]
                     THEN /\ msgs' = [msgs EXCEPT ![Succ(self)] = @ \cup {Id[self]}]
                     ELSE /\ TRUE
                          /\ msgs' = msgs
               /\ pc' = [pc EXCEPT ![self] = "Receive"]
               /\ UNCHANGED << candidateTag, initiator, state >>

Receive(self) == /\ pc[self] = "Receive"
                 /\ \E id \in msgs[self]:
                      LET removed == [msgs EXCEPT ![self] = @ \ {id}] IN
                        IF state[self] = "lost"
                           THEN /\ msgs' = [removed EXCEPT ![Succ(self)] = @ \cup {id}]
                                /\ state' = state
                           ELSE /\ IF id < Id[self]
                                      THEN /\ state' = [state EXCEPT ![self] = "lost"]
                                           /\ msgs' = [removed EXCEPT ![Succ(self)] = @ \cup {id}]
                                      ELSE /\ msgs' = removed
                                           /\ IF id = Id[self]
                                                 THEN /\ state' = [state EXCEPT ![self] = "won"]
                                                 ELSE /\ TRUE
                                                      /\ state' = state
                 /\ pc' = [pc EXCEPT ![self] = "Receive"]
                 /\ UNCHANGED << candidateTag, initiator >>

node(self) == Start(self) \/ Receive(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in Node: node(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Node : WF_vars(node(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Handle(n,id) ==
  /\ n \in Node /\ pc[n] = "Receive" /\ id \in msgs[n]
  /\ LET removed == [msgs EXCEPT ![n] = @ \ {id}]
     IN IF state[n] = "lost"
          THEN /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}] /\ UNCHANGED state
          ELSE IF id < Id[n]
            THEN /\ state' = [state EXCEPT ![n] = "lost"]
                 /\ msgs' = [removed EXCEPT ![Succ(n)] = @ \cup {id}]
            ELSE /\ msgs' = removed
                 /\ state' = IF id = Id[n] THEN [state EXCEPT ![n] = "won"] ELSE state
  /\ UNCHANGED <<pc, initiator, candidateTag>>
TypeOK ==
  /\ msgs \in [Node -> SUBSET IdSet] /\ pc \in [Node -> {"Start","Receive","Done"}]
  /\ initiator \in [Node -> BOOLEAN] /\ state \in [Node -> {"cand","lost","won"}]
  /\ candidateTag = 0
WinnerCorrect ==
  \A n \in Node : state[n] = "won" =>
    /\ initiator[n]
    /\ \A m \in Node \ {n} : /\ state[m] = "lost" /\ initiator[m] => Id[m] > Id[n]
Safety == TypeOK /\ WinnerCorrect /\ Cardinality({n \in Node : state[n] = "won"}) <= 1
Liveness == (\E n \in Node : state[n] = "cand") => <>(\E n \in Node : state[n] = "won")
StateConstraint == TRUE
=============================================================================
