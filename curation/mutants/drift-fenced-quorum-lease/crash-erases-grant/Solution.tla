------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Server, Client, NoClient, MaxTime, Drift, LeaseSpan, MaxFence, MaxUse

VARIABLES realTime, clock, phase, attemptFence, responses, responseUntil,
          deadline, active, up, grantOwner, grantFence, grantUntil,
          resourceFence, uses

Vars == <<realTime, clock, phase, attemptFence, responses, responseUntil,
          deadline, active, up, grantOwner, grantFence, grantUntil,
          resourceFence, uses>>

Actor == Server \cup Client

Symmetry == Permutations(Server) \cup Permutations(Client)

IsQuorum(Q) ==
    /\ Q \subseteq Server
    /\ 2 * Cardinality(Q) > Cardinality(Server)

MinOf(S) == CHOOSE x \in S : \A y \in S : x <= y

ReturnedDeadlines(c) == {responseUntil[c][s] : s \in responses[c]}

ValidActive(c) ==
    /\ c \in active
    /\ phase[c] \in {"active", "renewing"}
    /\ clock[c] < deadline[c]

LiveClients == {c \in Client : ValidActive(c)}

Eligible(s, c) ==
    /\ s \in up
    /\ phase[c] = "collecting"
    /\ clock[s] >= grantUntil[s]
    /\ attemptFence[c] > grantFence[s]

EligibleQuorum(c) ==
    \E Q \in SUBSET Server :
      /\ IsQuorum(Q)
      /\ \A s \in Q : Eligible(s, c)

UsableResponse(s, c) ==
    /\ s \in up
    /\ s \in responses[c]
    /\ grantOwner[s] = c
    /\ grantFence[s] = attemptFence[c]
    /\ responseUntil[c][s] = grantUntil[s]

AcquisitionReady(c) ==
    /\ phase[c] = "collecting"
    /\ \E Q \in SUBSET Server :
         /\ IsQuorum(Q)
         /\ \A s \in Q : Eligible(s, c) \/ UsableResponse(s, c)

QuorumReady(c, Q) ==
    /\ phase[c] = "collecting"
    /\ IsQuorum(Q)
    /\ \A s \in Q : Eligible(s, c) \/ UsableResponse(s, c)

Init ==
    /\ realTime = 0
    /\ clock = [a \in Actor |-> 0]
    /\ phase = [c \in Client |-> "idle"]
    /\ attemptFence = [c \in Client |-> 0]
    /\ responses = [c \in Client |-> {}]
    /\ responseUntil = [c \in Client |-> [s \in Server |-> 0]]
    /\ deadline = [c \in Client |-> 0]
    /\ active = {}
    /\ up = Server
    /\ grantOwner = [s \in Server |-> NoClient]
    /\ grantFence = [s \in Server |-> 0]
    /\ grantUntil = [s \in Server |-> 0]
    /\ resourceFence = 0
    /\ uses = [c \in Client |-> 0]

BeginAcquire(c, f) ==
    /\ c \in Client
    /\ f \in 1..MaxFence
    /\ phase[c] = "idle"
    /\ c \notin active
    /\ phase' = [phase EXCEPT ![c] = "collecting"]
    /\ attemptFence' = [attemptFence EXCEPT ![c] = f]
    /\ responses' = [responses EXCEPT ![c] = {}]
    /\ responseUntil' =
         [responseUntil EXCEPT ![c] = [s \in Server |-> 0]]
    /\ deadline' = [deadline EXCEPT ![c] = 0]
    /\ UNCHANGED <<realTime, clock, active, up, grantOwner, grantFence,
                   grantUntil, resourceFence, uses>>

Grant(s, c) ==
    /\ s \in Server
    /\ c \in Client
    /\ Eligible(s, c)
    /\ clock[s] + LeaseSpan <= MaxTime + LeaseSpan
    /\ grantOwner' = [grantOwner EXCEPT ![s] = c]
    /\ grantFence' = [grantFence EXCEPT ![s] = attemptFence[c]]
    /\ grantUntil' = [grantUntil EXCEPT ![s] = clock[s] + LeaseSpan]
    /\ responses' = [responses EXCEPT ![c] = @ \cup {s}]
    /\ responseUntil' =
         [responseUntil EXCEPT ![c][s] = clock[s] + LeaseSpan]
    /\ UNCHANGED <<realTime, clock, phase, attemptFence, deadline, active, up,
                   resourceFence, uses>>

Activate(c) ==
    /\ c \in Client
    /\ phase[c] = "collecting"
    /\ IsQuorum(responses[c])
    /\ MinOf(ReturnedDeadlines(c)) > 2 * Drift + clock[c]
    /\ phase' = [phase EXCEPT ![c] = "active"]
    /\ deadline' =
         [deadline EXCEPT ![c] = MinOf(ReturnedDeadlines(c)) - 2 * Drift]
    /\ active' = active \cup {c}
    /\ UNCHANGED <<realTime, clock, attemptFence, responses, responseUntil, up,
                   grantOwner, grantFence, grantUntil, resourceFence, uses>>

BeginRenew(c) ==
    /\ c \in Client
    /\ ValidActive(c)
    /\ phase[c] = "active"
    /\ phase' = [phase EXCEPT ![c] = "renewing"]
    /\ responses' = [responses EXCEPT ![c] = {}]
    /\ responseUntil' =
         [responseUntil EXCEPT ![c] = [s \in Server |-> 0]]
    /\ UNCHANGED <<realTime, clock, attemptFence, deadline, active, up,
                   grantOwner, grantFence, grantUntil, resourceFence, uses>>

RenewGrant(s, c) ==
    /\ s \in Server
    /\ c \in Client
    /\ s \in up
    /\ phase[c] = "renewing"
    /\ grantOwner[s] = c
    /\ grantFence[s] = attemptFence[c]
    /\ clock[s] < grantUntil[s]
    /\ grantUntil' = [grantUntil EXCEPT ![s] = clock[s] + LeaseSpan]
    /\ responses' = [responses EXCEPT ![c] = @ \cup {s}]
    /\ responseUntil' =
         [responseUntil EXCEPT ![c][s] = clock[s] + LeaseSpan]
    /\ UNCHANGED <<realTime, clock, phase, attemptFence, deadline, active, up,
                   grantOwner, grantFence, resourceFence, uses>>

FinishRenew(c) ==
    /\ c \in Client
    /\ phase[c] = "renewing"
    /\ IsQuorum(responses[c])
    /\ MinOf(ReturnedDeadlines(c)) > 2 * Drift + clock[c]
    /\ phase' = [phase EXCEPT ![c] = "active"]
    /\ deadline' =
         [deadline EXCEPT ![c] = MinOf(ReturnedDeadlines(c)) - 2 * Drift]
    /\ UNCHANGED <<realTime, clock, attemptFence, responses, responseUntil,
                   active, up, grantOwner, grantFence, grantUntil,
                   resourceFence, uses>>

Use(c) ==
    /\ c \in Client
    /\ phase[c] \in {"active", "renewing"}
    /\ c \in active
    /\ attemptFence[c] >= resourceFence
    /\ uses[c] < MaxUse
    /\ resourceFence' = attemptFence[c]
    /\ uses' = [uses EXCEPT ![c] = @ + 1]
    /\ UNCHANGED <<realTime, clock, phase, attemptFence, responses,
                   responseUntil, deadline, active, up, grantOwner,
                   grantFence, grantUntil>>

Relinquish(c) ==
    /\ c \in Client
    /\ c \in active
    /\ phase[c] \in {"active", "renewing"}
    /\ active' = active \ {c}
    /\ phase' = [phase EXCEPT ![c] = "idle"]
    /\ responses' = [responses EXCEPT ![c] = {}]
    /\ responseUntil' =
         [responseUntil EXCEPT ![c] = [s \in Server |-> 0]]
    /\ deadline' = [deadline EXCEPT ![c] = 0]
    /\ UNCHANGED <<realTime, clock, attemptFence, up, grantOwner, grantFence,
                   grantUntil, resourceFence, uses>>

Tick(a) ==
    /\ a \in Actor
    /\ clock[a] < MaxTime
    /\ clock[a] + 1 <= realTime + Drift
    /\ clock' = [clock EXCEPT ![a] = @ + 1]
    /\ UNCHANGED <<realTime, phase, attemptFence, responses, responseUntil,
                   deadline, active, up, grantOwner, grantFence, grantUntil,
                   resourceFence, uses>>

AdvanceReal ==
    /\ realTime < MaxTime
    /\ \A a \in Actor : clock[a] + Drift >= realTime + 1
    /\ realTime' = realTime + 1
    /\ UNCHANGED <<clock, phase, attemptFence, responses, responseUntil,
                   deadline, active, up, grantOwner, grantFence, grantUntil,
                   resourceFence, uses>>

Crash(s) ==
    /\ s \in Server
    /\ s \in up
    /\ up' = up \ {s}
    /\ grantOwner' = [grantOwner EXCEPT ![s] = NoClient]
    /\ grantFence' = [grantFence EXCEPT ![s] = 0]
    /\ grantUntil' = [grantUntil EXCEPT ![s] = 0]
    /\ UNCHANGED <<realTime, clock, phase, attemptFence, responses,
                   responseUntil, deadline, active, resourceFence, uses>>

Recover(s) ==
    /\ s \in Server
    /\ s \notin up
    /\ up' = up \cup {s}
    /\ UNCHANGED <<realTime, clock, phase, attemptFence, responses,
                   responseUntil, deadline, active, grantOwner, grantFence,
                   grantUntil, resourceFence, uses>>

Next ==
    \/ \E c \in Client, f \in 1..MaxFence : BeginAcquire(c, f)
    \/ \E s \in Server, c \in Client : Grant(s, c)
    \/ \E c \in Client : Activate(c)
    \/ \E c \in Client : BeginRenew(c)
    \/ \E s \in Server, c \in Client : RenewGrant(s, c)
    \/ \E c \in Client : FinishRenew(c)
    \/ \E c \in Client : Use(c)
    \/ \E c \in Client : Relinquish(c)
    \/ \E a \in Actor : Tick(a)
    \/ AdvanceReal
    \/ \E s \in Server : Crash(s)
    \/ \E s \in Server : Recover(s)

ClockOK ==
    \A a \in Actor :
      /\ clock[a] <= realTime + Drift
      /\ realTime <= clock[a] + Drift

TypeOK ==
    /\ Server # {}
    /\ Client # {}
    /\ Server \cap Client = {}
    /\ NoClient \notin Client
    /\ MaxTime \in Nat
    /\ Drift \in Nat
    /\ LeaseSpan \in Nat
    /\ LeaseSpan > 2 * Drift
    /\ MaxFence \in Nat \ {0}
    /\ MaxUse \in Nat \ {0}
    /\ realTime \in 0..MaxTime
    /\ clock \in [Actor -> 0..MaxTime]
    /\ ClockOK
    /\ phase \in [Client -> {"idle", "collecting", "active", "renewing"}]
    /\ attemptFence \in [Client -> 0..MaxFence]
    /\ responses \in [Client -> SUBSET Server]
    /\ responseUntil \in
         [Client -> [Server -> 0..(MaxTime + LeaseSpan)]]
    /\ deadline \in [Client -> 0..(MaxTime + LeaseSpan)]
    /\ active \in SUBSET Client
    /\ up \in SUBSET Server
    /\ grantOwner \in [Server -> Client \cup {NoClient}]
    /\ grantFence \in [Server -> 0..MaxFence]
    /\ grantUntil \in [Server -> 0..(MaxTime + LeaseSpan)]
    /\ resourceFence \in 0..MaxFence
    /\ uses \in [Client -> 0..MaxUse]

ActiveHasQuorum(c) ==
    ValidActive(c) =>
      \E Q \in SUBSET Server :
        /\ IsQuorum(Q)
        /\ \A s \in Q :
             /\ grantOwner[s] = c
             /\ grantFence[s] = attemptFence[c]
             /\ deadline[c] + 2 * Drift <= grantUntil[s]

LeaseSafety ==
    /\ Cardinality(LiveClients) <= 1
    /\ \A c \in Client : ActiveHasQuorum(c)

Safety == TypeOK /\ LeaseSafety

GrantFairness ==
    \A s \in Server, c \in Client : WF_Vars(Grant(s, c))

RenewFairness ==
    \A s \in Server, c \in Client : WF_Vars(RenewGrant(s, c))

FinishFairness ==
    /\ \A c \in Client : WF_Vars(Activate(c))
    /\ \A c \in Client : WF_Vars(FinishRenew(c))

Fairness == GrantFairness /\ RenewFairness /\ FinishFairness

Spec == Init /\ [][Next]_Vars /\ Fairness

Liveness ==
    \A c \in Client, Q \in SUBSET Server :
      QuorumReady(c, Q) ~> (~QuorumReady(c, Q) \/ c \in active)

StateConstraint ==
    /\ realTime <= MaxTime
    /\ \A c \in Client : uses[c] <= MaxUse
    /\ Cardinality(Server \ up) <= 1
    /\ \A c \in Client : Cardinality(responses[c]) <=
         (Cardinality(Server) \div 2) + 1
    /\ Cardinality({c \in Client :
          phase[c] \in {"collecting", "renewing"}}) <= 1

=============================================================================
