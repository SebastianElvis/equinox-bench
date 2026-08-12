----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS N, Id
VARIABLES V2, V3, V1, V4

\* O4 is the set of positions in the ring.
O4 == 1..N

\* O2 is the set of election states.
O2 == {"candidate", "lost", "won"}

\* The nodes that initiated the current election.
O5 == {n \in O4 : V3[n]}

\* The identities of the initiating nodes.
O6 == {Id[n] : n \in O5}

\* The nodes that have won the election.
O7 == {n \in O4 : V4[n] = "won"}

\* Type and constant assumptions.
O8 == /\ N \in (Nat \ {0})
      /\ Id \in [O4 -> Nat]
      /\ \A i, j \in O4 : Id[i] = Id[j] => i = j
      /\ V1 \in BOOLEAN
      /\ V2 \in [O4 -> SUBSET {Id[n] : n \in O4}]
      /\ V3 \in [O4 -> BOOLEAN]
      /\ V4 \in [O4 -> O2]

\* The successor of n in the unidirectional ring.
O9(n) == IF n = N THEN 1 ELSE n + 1

\* A winner has the least identity among all initiators.  There can be only
\* one winner because identities are distinct.
O1 == /\ \A n \in O7 :
            /\ n \in O5
            /\ \A m \in O5 : Id[n] <= Id[m]
      /\ \A i, j \in O7 : i = j

\* An election eventually elects its least initiating identity.  No result
\* is required when no node initiates an election.
O3 == O5 = {} \/ <>(\E n \in O4 :
                    /\ V4[n] = "won"
                    /\ n \in O5
                    /\ \A m \in O5 : Id[n] <= Id[m])

Init == /\ N \in (Nat \ {0})
        /\ Id \in [O4 -> Nat]
        /\ \A i, j \in O4 : Id[i] = Id[j] => i = j
        /\ V1 = FALSE
        /\ V2 = [n \in O4 |-> {}]
        /\ V3 \in [O4 -> BOOLEAN]
        /\ V4 = [n \in O4 |-> IF V3[n] THEN "candidate" ELSE "lost"]

\* Start the election.  Every initiator sends its own identity to its
\* successor before any receive action can occur.
A1 == /\ ~V1
      /\ V1' = TRUE
      /\ V2' = [n \in O4 |->
                   V2[n] \cup
                     {Id[p] : p \in {q \in O4 : V3[q] /\ O9(q) = n}}]
      /\ UNCHANGED <<V3, V4>>

\* A lost node relays one received identity.
A2(self) == /\ self \in O4
            /\ V1
            /\ V4[self] = "lost"
            /\ \E id \in V2[self] :
                 /\ V2' = [n \in O4 |->
                      IF n = self /\ n = O9(self) THEN
                        (V2[n] \ {id}) \cup {id}
                      ELSE IF n = self THEN V2[n] \ {id}
                      ELSE IF n = O9(self) THEN V2[n] \cup {id}
                      ELSE V2[n]]
                 /\ UNCHANGED <<V1, V3, V4>>

\* A candidate relays a smaller identity and becomes lost.
A3(self) == /\ self \in O4
            /\ V1
            /\ V4[self] = "candidate"
            /\ \E id \in V2[self] :
                 /\ id < Id[self]
                 /\ V2' = [n \in O4 |->
                      IF n = self /\ n = O9(self) THEN
                        (V2[n] \ {id}) \cup {id}
                      ELSE IF n = self THEN V2[n] \ {id}
                      ELSE IF n = O9(self) THEN V2[n] \cup {id}
                      ELSE V2[n]]
                 /\ V4' = [V4 EXCEPT ![self] = "lost"]
                 /\ UNCHANGED <<V1, V3>>

\* A candidate discards a larger identity.  It wins when its own identity
\* returns to it.
A4(self) == /\ self \in O4
            /\ V1
            /\ V4[self] = "candidate"
            /\ \E id \in V2[self] :
                 /\ id >= Id[self]
                 /\ V2' = [n \in O4 |->
                      IF n = self THEN V2[n] \ {id} ELSE V2[n]]
                 /\ V4' = IF id = Id[self]
                            THEN [V4 EXCEPT ![self] = "won"]
                            ELSE V4
                 /\ UNCHANGED <<V1, V3>>

Next == A1 \/ \E self \in O4 : A2(self) \/ A3(self) \/ A4(self)

Spec == /\ Init
        /\ [][Next]_<<V2, V3, V1, V4>>
        /\ WF_<<V2, V3, V1, V4>>(A1)
        /\ \A self \in O4 :
             WF_<<V2, V3, V1, V4>>(A2(self) \/ A3(self) \/ A4(self))

=============================================================================
