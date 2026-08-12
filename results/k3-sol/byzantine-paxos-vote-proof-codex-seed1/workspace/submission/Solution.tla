----------------------------- MODULE Solution -----------------------------
EXTENDS Integers

CONSTANTS Value, Acceptor, Quorum, Ballot

VARIABLES V2, V1

vars == <<V2, V1>>

(* O14 states that an acceptor voted for a value in a ballot. *)
O14(a, b, v) == <<b, v>> \in V2[a]

(* O3 states that an acceptor voted in a ballot. *)
O3(a, b) == \E v \in Value : O14(a, b, v)

(* O2 states that a quorum chose a value in a ballot. *)
O2(b, v) ==
    \E q \in Quorum : \A a \in q : O14(a, b, v)

(* O1 is the refinement value for the abstract chosen set. *)
O1 == {v \in Value : \E b \in Ballot : O2(b, v)}

(*
O7 states that a value is safe in a ballot. For each earlier ballot, one
quorum blocks every different value. A member blocks the ballot when it
voted for the value, or when it passed the ballot without a vote.
*)
O7(b, v) ==
    \A c \in Ballot :
        c < b =>
            \E q \in Quorum :
                \A a \in q :
                    \/ O14(a, c, v)
                    \/ /\ V1[a] > c
                       /\ ~O3(a, c)

(* The abstract consensus state starts empty. *)
O4 == O1 = {}

(* O5 is the abstract agreement condition. *)
O5 == \A v1, v2 \in O1 : v1 = v2

(* A3 is the abstract consensus choice action. *)
A3 ==
    /\ O1 = {}
    /\ \E v \in Value : O1' = {v}

(* O6 is the abstract consensus specification under the O1 mapping. *)
O6 == O4 /\ [][A3]_O1

Init ==
    /\ V2 = [a \in Acceptor |-> {}]
    /\ V1 = [a \in Acceptor |-> -1]

(* A1 raises one acceptor's highest ballot. *)
A1(self, b) ==
    /\ self \in Acceptor
    /\ b \in Ballot
    /\ b > V1[self]
    /\ V1' = [V1 EXCEPT ![self] = b]
    /\ UNCHANGED V2

(* A4 adds one safe and compatible vote. *)
A4(self, b, v) ==
    /\ self \in Acceptor
    /\ b \in Ballot
    /\ v \in Value
    /\ b >= V1[self]
    /\ ~O3(self, b)
    /\ \A a \in Acceptor \ {self} :
           \A w \in Value : O14(a, b, w) => w = v
    /\ O7(b, v)
    /\ V2' = [V2 EXCEPT ![self] = @ \cup {<<b, v>>}]
    /\ V1' = [V1 EXCEPT ![self] = b]

(* A2 selects a value for a vote. *)
A2(self, b) == \E v \in Value : A4(self, b, v)

(* A5 selects one bounded ballot for one acceptor. *)
A5(self) ==
    \E b \in Ballot :
        \/ A1(self, b)
        \/ A2(self, b)

Next == \E self \in Acceptor : A5(self)

Spec == Init /\ [][Next]_vars

(* O8 checks the domains of both state functions. *)
O8 ==
    /\ DOMAIN V2 = Acceptor
    /\ DOMAIN V1 = Acceptor

(* O9 states agreement between all chosen values. *)
O9 ==
    \A b1, b2 \in Ballot :
        \A v1, v2 \in Value :
            O2(b1, v1) /\ O2(b2, v2) => v1 = v2

(* O10 states that one acceptor votes once in each ballot. *)
O10 ==
    \A a \in Acceptor :
        \A b \in Ballot :
            \A v1, v2 \in Value :
                O14(a, b, v1) /\ O14(a, b, v2) => v1 = v2

(* O11 states that every recorded vote is safe. *)
O11 ==
    \A a \in Acceptor :
        \A b \in Ballot :
            \A v \in Value : O14(a, b, v) => O7(b, v)

(* O12 states that two acceptors do not conflict in one ballot. *)
O12 ==
    \A a1, a2 \in Acceptor :
        \A b \in Ballot :
            \A v1, v2 \in Value :
                O14(a1, b, v1) /\ O14(a2, b, v2) => v1 = v2

(* O13 states that no vote is higher than the acceptor's highest ballot. *)
O13 ==
    \A a \in Acceptor :
        \A b \in Ballot : b > V1[a] => ~O3(a, b)

(* O15 collects the state invariants. *)
O15 == O8 /\ O9 /\ O10 /\ O11 /\ O12 /\ O13

=============================================================================
