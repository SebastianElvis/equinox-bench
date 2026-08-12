-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Specification of an allocator managing a finite set of resources:       *)
(* - Clients can request sets of resources whenever all their previous     *)
(*   requests have been satisfied and they hold no resources.              *)
(* - Requests can be partly fulfilled, and resources can be returned even  *)
(*   before the entire request has been satisfied.                         *)
(* - The allocator maintains a schedule: a sequence of the clients with    *)
(*   outstanding requests. Allocations may happen out of schedule order,   *)
(*   but a resource may be given to a client only when no client that is   *)
(*   scheduled earlier still requests that resource.                       *)
(***************************************************************************)
EXTENDS FiniteSets, Sequences, Naturals, TLC

CONSTANTS Clients,     \* the set of clients
          Resources    \* the (finite) set of resources

SchedulingAllocatorAssumptions == IsFiniteSet(Resources)

ASSUME SchedulingAllocatorAssumptions

VARIABLES
  V3,   \* V3[c] : set of resources requested by client c and not yet allocated
  V1,   \* V1[c] : set of resources currently held by client c
  V2    \* the schedule: sequence of clients with outstanding requests

(***************************************************************************)
(* Auxiliary state functions.                                              *)
(***************************************************************************)

(* The set of resources that are not allocated to any client. *)
O15 == Resources \ (UNION {V1[c] : c \in Clients})

(* The range of a function (in particular, of a sequence). *)
O10(f) == { f[x] : x \in DOMAIN f }

(* The set of clients with outstanding requests that are not scheduled yet. *)
O16 == { c \in Clients : V3[c] # {} /\ c \notin O10(V2) }

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O13 ==
  /\ V3 \in [Clients -> SUBSET Resources]
  /\ V1 \in [Clients -> SUBSET Resources]
  /\ V2 \in Seq(Clients)

(***************************************************************************)
(* Sequence operators.                                                     *)
(***************************************************************************)

(* The set of all sequences that are permutations of the finite set S. *)
O8(S) ==
  LET perms[ss \in SUBSET S] ==
        IF ss = {}
        THEN { <<>> }
        ELSE LET ps == [ x \in ss |->
                           { Append(sq,x) : sq \in perms[ss \ {x}] } ]
             IN  UNION { ps[x] : x \in ss }
  IN  perms[S]

(* The sequence obtained from seq by removing its i-th element. *)
O5(seq, i) == SubSeq(seq, 1, i-1) \o SubSeq(seq, i+1, Len(seq))

(***************************************************************************)
(* Initial condition and actions.                                          *)
(***************************************************************************)
Init ==
  /\ V3 = [c \in Clients |-> {}]
  /\ V1 = [c \in Clients |-> {}]
  /\ V2 = <<>>

(* A client c that holds no resources and has no outstanding request  *)
(* may request the nonempty set S of resources.                       *)
A2(c, S) ==
  /\ V3[c] = {}
  /\ V1[c] = {}
  /\ S # {}
  /\ V3' = [V3 EXCEPT ![c] = S]
  /\ UNCHANGED <<V1, V2>>

(* Allocation of a nonempty set S of available resources to a scheduled  *)
(* client c that requests them, provided that no client scheduled ahead  *)
(* of c requests any resource in S. Client c is removed from the         *)
(* schedule iff this allocation satisfies its entire request.            *)
A1(c, S) ==
  /\ S # {}
  /\ S \subseteq O15 \cap V3[c]
  /\ \E i \in DOMAIN V2 :
        /\ V2[i] = c
        /\ \A j \in 1..i-1 : V3[V2[j]] \cap S = {}
        /\ V2' = IF S = V3[c] THEN O5(V2, i) ELSE V2
  /\ V1' = [V1 EXCEPT ![c] = @ \cup S]
  /\ V3' = [V3 EXCEPT ![c] = @ \ S]

(* Client c returns the nonempty set S of resources that it holds. *)
A3(c, S) ==
  /\ S # {}
  /\ S \subseteq V1[c]
  /\ V1' = [V1 EXCEPT ![c] = @ \ S]
  /\ UNCHANGED <<V3, V2>>

(* The allocator extends the schedule by an arbitrary permutation of the *)
(* clients with unscheduled outstanding requests.                        *)
A4 ==
  /\ O16 # {}
  /\ \E sq \in O8(O16) : V2' = V2 \o sq
  /\ UNCHANGED <<V3, V1>>

Next ==
  \/ \E c \in Clients, S \in SUBSET Resources :
        A2(c, S) \/ A1(c, S) \/ A3(c, S)
  \/ A4

(***************************************************************************)
(* Fairness and the overall specification.                                 *)
(***************************************************************************)
O7 ==
  /\ \A c \in Clients : WF_<<V3, V1, V2>>(A3(c, V1[c]))
  /\ \A c \in Clients :
        WF_<<V3, V1, V2>>(\E S \in SUBSET Resources : A1(c, S))
  /\ WF_<<V3, V1, V2>>(A4)

O1 == Init /\ [][Next]_<<V3, V1, V2>> /\ O7

(***************************************************************************)
(* Safety properties.                                                      *)
(***************************************************************************)

(* No resource is allocated to two different clients at the same time. *)
O11 ==
  \A c1, c2 \in Clients : c1 # c2 => V1[c1] \cap V1[c2] = {}

(* The clients that do not appear in the schedule. *)
O14 == Clients \ O10(V2)

(* The set of resources that the i-th scheduled client may eventually    *)
(* obtain: those currently free, those held or still requested by the    *)
(* clients scheduled before it, and those held by unscheduled clients    *)
(* (which have no outstanding request and will therefore return them).   *)
O9(i) ==
  O15
  \cup (UNION {V3[V2[j]] \cup V1[V2[j]] : j \in 1..i-1})
  \cup (UNION {V1[c] : c \in O14})

(* The main invariant of the allocator:                                  *)
(* - every scheduled client has an outstanding request,                  *)
(* - a client never holds a resource that is requested by a client       *)
(*   scheduled ahead of it,                                              *)
(* - the request of every scheduled client can eventually be satisfied   *)
(*   from the resources reserved for it.                                 *)
O2 ==
  /\ \A i \in DOMAIN V2 : V3[V2[i]] # {}
  /\ \A i \in DOMAIN V2 :
        \A j \in 1..i-1 : V1[V2[i]] \cap V3[V2[j]] = {}
  /\ \A i \in DOMAIN V2 : V3[V2[i]] \subseteq O9(i)

(***************************************************************************)
(* Liveness properties.                                                    *)
(***************************************************************************)

(* Clients that hold resources and have no outstanding request        *)
(* eventually return everything they hold.                            *)
O4 ==
  \A c \in Clients : (V3[c] = {} /\ V1[c] # {}) ~> (V1[c] = {})

(* Every requested resource is eventually allocated to the requester. *)
O3 ==
  \A c \in Clients, r \in Resources : r \in V3[c] ~> r \in V1[c]

(* Every client is infinitely often free of outstanding requests. *)
O6 ==
  \A c \in Clients : []<>(V3[c] = {})

(***************************************************************************)
(* Symmetry: only the resources may be permuted (the schedule breaks       *)
(* the symmetry between clients).                                          *)
(***************************************************************************)
O12 == Permutations(Resources)

=============================================================================
