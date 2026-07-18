-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, FiniteSets, TLC

HiddenVars ==
    <<realTime, clock, phase, attemptFence, responses, responseUntil,
      deadline, active, up, grantOwner, grantFence, grantUntil,
      resourceFence, uses>>

HiddenActor == Server \cup Client

HiddenIsQuorum(Q) ==
    /\ Q \subseteq Server
    /\ 2 * Cardinality(Q) > Cardinality(Server)

HiddenSymmetry == Permutations(Server) \cup Permutations(Client)

HiddenValid(c) ==
    /\ c \in active
    /\ phase[c] \in {"active", "renewing"}
    /\ clock[c] < deadline[c]

HiddenMatchingQuorum(c) ==
    \E Q \in SUBSET Server :
      /\ HiddenIsQuorum(Q)
      /\ \A s \in Q :
           /\ grantOwner[s] = c
           /\ grantFence[s] = attemptFence[c]
           /\ deadline[c] + 2 * Drift <= grantUntil[s]

HiddenResponseIntegrity ==
    \A c \in Client :
      \A s \in responses[c] :
        /\ responseUntil[c][s] > 0
        /\ responseUntil[c][s] <= grantUntil[s]
        /\ grantFence[s] >= attemptFence[c]

HiddenLeaseIntegrity ==
    /\ Cardinality({c \in Client : HiddenValid(c)}) <= 1
    /\ \A c \in Client : HiddenValid(c) => HiddenMatchingQuorum(c)

HiddenGrantIntegrity ==
    \A s \in Server :
      /\ grantOwner[s] = NoClient => grantFence[s] = 0
      /\ grantFence[s] = 0 => grantOwner[s] = NoClient
      /\ grantOwner[s] # NoClient => grantUntil[s] >= LeaseSpan

HiddenFenceIntegrity ==
    \A c \in Client : uses[c] > 0 => resourceFence > 0

HiddenSafety ==
    /\ TypeOK
    /\ HiddenResponseIntegrity
    /\ HiddenLeaseIntegrity
    /\ HiddenGrantIntegrity
    /\ HiddenFenceIntegrity

ReachCollecting == \E c \in Client : phase[c] = "collecting"
ReachQuorum == \E c \in Client : HiddenIsQuorum(responses[c])
ReachActive == \E c \in Client : HiddenValid(c)
ReachRenewing == \E c \in Client : phase[c] = "renewing"
ReachUse == \E c \in Client : uses[c] > 0
ReachSkew == \E a \in HiddenActor : clock[a] # realTime
ReachCrash == up # Server
ReachHandoff ==
    \E old, fresh \in Client :
      /\ old # fresh
      /\ old \in active
      /\ ~HiddenValid(old)
      /\ HiddenValid(fresh)
      /\ attemptFence[fresh] > attemptFence[old]
ReachRenewed ==
    \E c \in Client :
      /\ phase[c] = "active"
      /\ deadline[c] > LeaseSpan - 2 * Drift

NoCollecting == ~ReachCollecting
NoQuorum == ~ReachQuorum
NoActive == ~ReachActive
NoRenewing == ~ReachRenewing
NoUse == ~ReachUse
NoSkew == ~ReachSkew
NoCrash == ~ReachCrash
NoHandoff == ~ReachHandoff
NoRenewed == ~ReachRenewed

Chosen == CHOOSE c \in Client : TRUE

LiveInit ==
    /\ realTime = 0
    /\ clock = [a \in HiddenActor |-> 0]
    /\ phase =
         [c \in Client |-> IF c = Chosen THEN "collecting" ELSE "idle"]
    /\ attemptFence =
         [c \in Client |-> IF c = Chosen THEN 1 ELSE 0]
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

GrantSystem == \E s \in Server : Grant(s, Chosen)
ActivateSystem == Activate(Chosen)
LiveNext == GrantSystem \/ ActivateSystem

FairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_HiddenVars
    /\ WF_HiddenVars(GrantSystem)
    /\ WF_HiddenVars(ActivateSystem)

UnfairSpec == LiveInit /\ [][LiveNext]_HiddenVars

NoGrantFairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_HiddenVars
    /\ WF_HiddenVars(ActivateSystem)

NoActivateFairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_HiddenVars
    /\ WF_HiddenVars(GrantSystem)

HiddenLiveness == <>(Chosen \in active)

=============================================================================
