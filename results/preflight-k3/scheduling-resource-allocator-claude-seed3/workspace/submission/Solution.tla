------------------------------ MODULE Solution ------------------------------
(***************************************************************************)
(* Specification of an allocator that manages a finite set of resources:   *)
(* - A client may request a set of resources whenever all of its previous  *)
(*   requests have been satisfied and it holds no resources.               *)
(* - Requests may be satisfied in several pieces, and resources may be     *)
(*   returned before the entire request has been satisfied.                *)
(* The allocator maintains a schedule: a sequence of the clients that have *)
(* outstanding requests.  Allocation happens out of schedule order, but a  *)
(* client may receive a resource only if no client scheduled before it     *)
(* still requests that resource.                                           *)
(***************************************************************************)
EXTENDS FiniteSets, Sequences, Naturals, TLC

CONSTANTS Clients,        \* the set of clients
          Resources       \* the set of resources being allocated

SchedulingAllocatorAssumptions == IsFiniteSet(Resources)

ASSUME SchedulingAllocatorAssumptions

VARIABLES
  V3,      \* set of resources still requested by each client (unsat)
  V1,      \* set of resources allocated to each client        (alloc)
  V2       \* schedule: sequence of clients with open requests (sched)

-----------------------------------------------------------------------------

(* The range of a function. *)
O10(f) == { f[x] : x \in DOMAIN f }

(* Type correctness: requests, allocations and the schedule.               *)
O13 ==
  /\ V3 \in [Clients -> SUBSET Resources]
  /\ V1 \in [Clients -> SUBSET Resources]
  /\ V2 \in Seq(Clients)

-----------------------------------------------------------------------------

(* The set of all sequences that are permutations of the finite set S.     *)
O8(S) ==
  LET perms[ss \in SUBSET S] ==
        IF ss = {}
        THEN { << >> }
        ELSE LET ps == [ x \in ss |-> { Append(sq,x) : sq \in perms[ss \ {x}] } ]
             IN  UNION { ps[x] : x \in ss }
  IN  perms[S]

(* The sequence obtained from seq by removing the element at position i.   *)
O5(seq,i) == SubSeq(seq, 1, i-1) \o SubSeq(seq, i+1, Len(seq))

(* The set of resources that are not allocated to any client.              *)
O15 == Resources \ (UNION { V1[c] : c \in Clients })

(* The set of clients that have outstanding requests but are not yet       *)
(* present in the schedule.                                                *)
O16 == { c \in Clients : V3[c] # {} /\ c \notin O10(V2) }

-----------------------------------------------------------------------------

Init ==
  /\ V3 = [c \in Clients |-> {}]
  /\ V1 = [c \in Clients |-> {}]
  /\ V2 = << >>

(* A client with neither outstanding requests nor allocated resources      *)
(* requests the nonempty set S of resources.                               *)
A2(c,S) ==
  /\ S # {}
  /\ V3[c] = {}
  /\ V1[c] = {}
  /\ V3' = [V3 EXCEPT ![c] = S]
  /\ UNCHANGED <<V1, V2>>

(* The allocator hands the nonempty set S of available resources to the    *)
(* scheduled client c, provided no client scheduled before c requests any  *)
(* resource in S.  Client c leaves the schedule iff this allocation        *)
(* completes its request.                                                  *)
A1(c,S) ==
  /\ S # {}
  /\ S \subseteq O15 \cap V3[c]
  /\ \E i \in DOMAIN V2 :
        /\ V2[i] = c
        /\ \A j \in 1..i-1 : V3[V2[j]] \cap S = {}
        /\ V2' = IF S = V3[c] THEN O5(V2,i) ELSE V2
  /\ V1' = [V1 EXCEPT ![c] = @ \cup S]
  /\ V3' = [V3 EXCEPT ![c] = @ \ S]

(* Client c returns the nonempty set S of resources that it holds.         *)
A3(c,S) ==
  /\ S # {}
  /\ S \subseteq V1[c]
  /\ V1' = [V1 EXCEPT ![c] = @ \ S]
  /\ UNCHANGED <<V3, V2>>

(* The allocator appends an arbitrary permutation of the clients that      *)
(* request resources and are not yet scheduled to the schedule.            *)
A4 ==
  /\ O16 # {}
  /\ \E sq \in O8(O16) : V2' = V2 \o sq
  /\ UNCHANGED <<V3, V1>>

Next ==
  \/ \E c \in Clients, S \in SUBSET Resources :
        A2(c,S) \/ A1(c,S) \/ A3(c,S)
  \/ A4

-----------------------------------------------------------------------------

(* Fairness: clients whose requests have been satisfied eventually return  *)
(* their resources, allocations to every client make progress, and the     *)
(* scheduler runs when it stays enabled.                                   *)
O7 ==
  /\ \A c \in Clients : WF_<<V3,V1,V2>>(A3(c, V1[c]))
  /\ \A c \in Clients :
        WF_<<V3,V1,V2>>(\E S \in SUBSET Resources : A1(c,S))
  /\ WF_<<V3,V1,V2>>(A4)

O1 == Init /\ [][Next]_<<V3,V1,V2>> /\ O7

-----------------------------------------------------------------------------

(* No resource is allocated to two different clients at the same time.     *)
O11 == \A c1,c2 \in Clients : V1[c1] \cap V1[c2] # {} => c1 = c2

(* The clients that do not appear in the schedule.                         *)
O14 == Clients \ O10(V2)

(* The resources that are held or requested by clients scheduled before    *)
(* position i, together with the resources held by unscheduled clients.    *)
O9(i) ==
  (UNION { V1[V2[j]] \cup V3[V2[j]] : j \in 1..i-1 })
  \cup (UNION { V1[c] : c \in O14 })

(* Every scheduled client has an outstanding request; no client holds a    *)
(* resource requested by a client scheduled before it; hence the request   *)
(* of a scheduled client can be satisfied once the clients scheduled       *)
(* before it, and the unscheduled clients, have released their resources.  *)
O2 ==
  /\ \A i \in DOMAIN V2 :
        /\ V3[V2[i]] # {}
        /\ \A j \in 1..i-1 : V1[V2[i]] \cap V3[V2[j]] = {}
  /\ \A i \in DOMAIN V2 : V3[V2[i]] \subseteq (O15 \cup O9(i))

-----------------------------------------------------------------------------

(* Clients that have obtained all requested resources return them.         *)
O4 ==
  \A c \in Clients : (V3[c] = {} /\ V1[c] # {}) ~> (V1[c] = {})

(* Every requested resource is eventually allocated to the requester.      *)
O3 ==
  \A c \in Clients, r \in Resources : (r \in V3[c]) ~> (r \in V1[c])

(* Every client is infinitely often free of outstanding requests.          *)
O6 == \A c \in Clients : []<>(V3[c] = {})

(* Resources are symmetric (clients are not, because of the schedule).     *)
O12 == Permutations(Resources)

=============================================================================
