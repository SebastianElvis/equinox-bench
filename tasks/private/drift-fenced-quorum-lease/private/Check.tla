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

LiveInit == Init

InvokeSystem == BeginAcquire(Chosen, 1)
GrantSystem == \E s \in Server : Grant(s, Chosen)
ActivateSystem == Activate(Chosen)
LiveNext == InvokeSystem \/ GrantSystem \/ ActivateSystem

FairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_HiddenVars
    /\ WF_HiddenVars(InvokeSystem)
    /\ WF_HiddenVars(GrantSystem)
    /\ WF_HiddenVars(ActivateSystem)

UnfairSpec == LiveInit /\ [][LiveNext]_HiddenVars

NoGrantFairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_HiddenVars
    /\ WF_HiddenVars(InvokeSystem)
    /\ WF_HiddenVars(ActivateSystem)

NoActivateFairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_HiddenVars
    /\ WF_HiddenVars(InvokeSystem)
    /\ WF_HiddenVars(GrantSystem)

HiddenLiveness == <>(Chosen \in active)

HiddenEligible(s, c) ==
    /\ s \in up
    /\ phase[c] = "collecting"
    /\ clock[s] >= grantUntil[s]
    /\ attemptFence[c] > grantFence[s]

HiddenUsableResponse(s, c) ==
    /\ s \in up
    /\ s \in responses[c]
    /\ grantOwner[s] = c
    /\ grantFence[s] = attemptFence[c]
    /\ responseUntil[c][s] = grantUntil[s]

HiddenAcquisitionReady(c) ==
    /\ phase[c] = "collecting"
    /\ \E Q \in SUBSET Server :
         /\ HiddenIsQuorum(Q)
         /\ \A s \in Q :
              HiddenEligible(s, c) \/ HiddenUsableResponse(s, c)

HiddenQuorumReady(c, Q) ==
    /\ phase[c] = "collecting"
    /\ HiddenIsQuorum(Q)
    /\ \A s \in Q :
         HiddenEligible(s, c) \/ HiddenUsableResponse(s, c)

HiddenActivationReady(c) ==
    ENABLED Activate(c)

HiddenCandidateLiveness ==
    /\ \A c \in Client, Q \in SUBSET Server :
         HiddenQuorumReady(c, Q)
           ~> (~HiddenQuorumReady(c, Q) \/ c \in active)
    /\ \A c \in Client :
         HiddenActivationReady(c) ~> (c \in active)

\* Correct WF does not force grants that availability keeps only
\* intermittently enabled; blanket SF does.
HiddenRotatingAvailability ==
    \A s \in Server : []<>(s \in up)

HiddenAllUp == up = Server

HiddenRequiredFairness ==
    /\ \A s \in Server, c \in Client : WF_HiddenVars(Grant(s, c))
    /\ \A s \in Server, c \in Client : WF_HiddenVars(RenewGrant(s, c))
    /\ \A c \in Client : WF_HiddenVars(Activate(c))
    /\ \A c \in Client : WF_HiddenVars(FinishRenew(c))

HiddenStrongFairnessTrap ==
    \A c \in Client :
      (/\ HiddenRotatingAvailability
       /\ \A s \in Server : []<>HiddenEligible(s, c))
        => ((phase[c] = "collecting") ~> (c \in active))

=============================================================================
