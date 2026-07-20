------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Server, Client, NoClient, MaxTime, Drift, LeaseSpan, MaxFence, MaxUse

Actor == Server \cup Client

BeginAcquirers ==
    {<<"begin", c, f>> : c \in Client, f \in 1..MaxFence}
Granters == {<<"grant", s, c>> : s \in Server, c \in Client}
Activators == {<<"activate", c>> : c \in Client}
RenewBeginners == {<<"begin-renew", c>> : c \in Client}
RenewGranters == {<<"renew-grant", s, c>> : s \in Server, c \in Client}
RenewFinishers == {<<"finish-renew", c>> : c \in Client}
Users == {<<"use", c>> : c \in Client}
Relinquishers == {<<"relinquish", c>> : c \in Client}
Tickers == {<<"tick", a>> : a \in Actor}
RealAdvancers == {"advance-real"}
Crashers == {<<"crash", s>> : s \in Server}
Recoverers == {<<"recover", s>> : s \in Server}

(*
--algorithm DriftFencedQuorumLease {
variables
  realTime = 0,
  clock = [a \in Actor |-> 0],
  phase = [c \in Client |-> "idle"],
  attemptFence = [c \in Client |-> 0],
  responses = [c \in Client |-> {}],
  responseUntil = [c \in Client |-> [s \in Server |-> 0]],
  deadline = [c \in Client |-> 0],
  active = {},
  up = Server,
  grantOwner = [s \in Server |-> NoClient],
  grantFence = [s \in Server |-> 0],
  grantUntil = [s \in Server |-> 0],
  resourceFence = 0,
  uses = [c \in Client |-> 0];

define {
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

  UsableResponse(s, c) ==
      /\ s \in up
      /\ s \in responses[c]
      /\ grantOwner[s] = c
      /\ grantFence[s] = attemptFence[c]
      /\ responseUntil[c][s] = grantUntil[s]

  QuorumReady(c, Q) ==
      /\ phase[c] = "collecting"
      /\ IsQuorum(Q)
      /\ \A s \in Q : Eligible(s, c) \/ UsableResponse(s, c)
}

process (BeginAcquirer \in BeginAcquirers) {
BeginAcquireStep:
  while (TRUE) {
    await phase[self[2]] = "idle" /\ self[2] \notin active;
    phase[self[2]] := "collecting" ||
    attemptFence[self[2]] := self[3] ||
    responses[self[2]] := {} ||
    responseUntil[self[2]] := [s \in Server |-> 0] ||
    deadline[self[2]] := 0;
  };
}

fair process (Granter \in Granters) {
GrantStep:
  while (TRUE) {
    await Eligible(self[2], self[3]);
    grantOwner[self[2]] := self[3] ||
    grantFence[self[2]] := attemptFence[self[3]] ||
    grantUntil[self[2]] := clock[self[2]] + LeaseSpan ||
    responses[self[3]] := responses[self[3]] \cup {self[2]} ||
    responseUntil[self[3]][self[2]] := clock[self[2]] + LeaseSpan;
  };
}

fair process (Activator \in Activators) {
ActivateStep:
  while (TRUE) {
    await phase[self[2]] = "collecting"
          /\ IsQuorum(responses[self[2]])
          /\ MinOf(ReturnedDeadlines(self[2]))
                > 2 * Drift + clock[self[2]];
    phase[self[2]] := "active" ||
    deadline[self[2]] :=
        MinOf(ReturnedDeadlines(self[2])) - 2 * Drift ||
    active := active \cup {self[2]};
  };
}

process (RenewBeginner \in RenewBeginners) {
BeginRenewStep:
  while (TRUE) {
    await ValidActive(self[2]) /\ phase[self[2]] = "active";
    phase[self[2]] := "renewing" ||
    responses[self[2]] := {} ||
    responseUntil[self[2]] := [s \in Server |-> 0];
  };
}

fair process (RenewGranter \in RenewGranters) {
RenewGrantStep:
  while (TRUE) {
    await self[2] \in up
          /\ phase[self[3]] = "renewing"
          /\ grantOwner[self[2]] = self[3]
          /\ grantFence[self[2]] = attemptFence[self[3]]
          /\ clock[self[2]] < grantUntil[self[2]];
    grantUntil[self[2]] := clock[self[2]] + LeaseSpan ||
    responses[self[3]] := responses[self[3]] \cup {self[2]} ||
    responseUntil[self[3]][self[2]] := clock[self[2]] + LeaseSpan;
  };
}

fair process (RenewFinisher \in RenewFinishers) {
FinishRenewStep:
  while (TRUE) {
    await phase[self[2]] = "renewing"
          /\ IsQuorum(responses[self[2]])
          /\ MinOf(ReturnedDeadlines(self[2]))
                > 2 * Drift + clock[self[2]];
    phase[self[2]] := "active" ||
    deadline[self[2]] :=
        MinOf(ReturnedDeadlines(self[2])) - 2 * Drift;
  };
}

process (User \in Users) {
UseStep:
  while (TRUE) {
    await phase[self[2]] \in {"active", "renewing"}
          /\ self[2] \in active
          /\ attemptFence[self[2]] >= resourceFence
          /\ uses[self[2]] < MaxUse;
    resourceFence := attemptFence[self[2]] ||
    uses[self[2]] := uses[self[2]] + 1;
  };
}

process (Relinquisher \in Relinquishers) {
RelinquishStep:
  while (TRUE) {
    await self[2] \in active
          /\ phase[self[2]] \in {"active", "renewing"};
    active := active \ {self[2]} ||
    phase[self[2]] := "idle" ||
    responses[self[2]] := {} ||
    responseUntil[self[2]] := [s \in Server |-> 0] ||
    deadline[self[2]] := 0;
  };
}

process (Ticker \in Tickers) {
TickStep:
  while (TRUE) {
    await clock[self[2]] < MaxTime
          /\ clock[self[2]] + 1 <= realTime + Drift;
    clock[self[2]] := clock[self[2]] + 1;
  };
}

process (RealAdvancer \in RealAdvancers) {
AdvanceRealStep:
  while (TRUE) {
    await realTime < MaxTime
          /\ \A a \in Actor : clock[a] + Drift >= realTime + 1;
    realTime := realTime + 1;
  };
}

process (Crasher \in Crashers) {
CrashStep:
  while (TRUE) {
    await self[2] \in up;
    up := up \ {self[2]};
  };
}

process (Recoverer \in Recoverers) {
RecoverStep:
  while (TRUE) {
    await self[2] \notin up;
    up := up \cup {self[2]};
  };
}
}
*)
\* BEGIN TRANSLATION
VARIABLES realTime, clock, phase, attemptFence, responses, responseUntil, 
          deadline, active, up, grantOwner, grantFence, grantUntil, 
          resourceFence, uses

(* define statement *)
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

UsableResponse(s, c) ==
    /\ s \in up
    /\ s \in responses[c]
    /\ grantOwner[s] = c
    /\ grantFence[s] = attemptFence[c]
    /\ responseUntil[c][s] = grantUntil[s]

QuorumReady(c, Q) ==
    /\ phase[c] = "collecting"
    /\ IsQuorum(Q)
    /\ \A s \in Q : Eligible(s, c) \/ UsableResponse(s, c)


vars == << realTime, clock, phase, attemptFence, responses, responseUntil, 
           deadline, active, up, grantOwner, grantFence, grantUntil, 
           resourceFence, uses >>

ProcSet == (BeginAcquirers) \cup (Granters) \cup (Activators) \cup (RenewBeginners) \cup (RenewGranters) \cup (RenewFinishers) \cup (Users) \cup (Relinquishers) \cup (Tickers) \cup (RealAdvancers) \cup (Crashers) \cup (Recoverers)

Init == (* Global variables *)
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

BeginAcquirer(self) == /\ phase[self[2]] = "idle" /\ self[2] \notin active
                       /\ /\ attemptFence' = [attemptFence EXCEPT ![self[2]] = self[3]]
                          /\ deadline' = [deadline EXCEPT ![self[2]] = 0]
                          /\ phase' = [phase EXCEPT ![self[2]] = "collecting"]
                          /\ responseUntil' = [responseUntil EXCEPT ![self[2]] = [s \in Server |-> 0]]
                          /\ responses' = [responses EXCEPT ![self[2]] = {}]
                       /\ UNCHANGED << realTime, clock, active, up, grantOwner, 
                                       grantFence, grantUntil, resourceFence, 
                                       uses >>

Granter(self) == /\ Eligible(self[2], self[3])
                 /\ /\ grantFence' = [grantFence EXCEPT ![self[2]] = attemptFence[self[3]]]
                    /\ grantOwner' = [grantOwner EXCEPT ![self[2]] = self[3]]
                    /\ grantUntil' = [grantUntil EXCEPT ![self[2]] = clock[self[2]] + LeaseSpan]
                    /\ responseUntil' = [responseUntil EXCEPT ![self[3]][self[2]] = clock[self[2]] + LeaseSpan]
                    /\ responses' = [responses EXCEPT ![self[3]] = responses[self[3]] \cup {self[2]}]
                 /\ UNCHANGED << realTime, clock, phase, attemptFence, 
                                 deadline, active, up, resourceFence, uses >>

Activator(self) == /\ phase[self[2]] = "collecting"
                      /\ IsQuorum(responses[self[2]])
                      /\ MinOf(ReturnedDeadlines(self[2]))
                            > 2 * Drift + clock[self[2]]
                   /\ /\ active' = (active \cup {self[2]})
                      /\ deadline' = [deadline EXCEPT ![self[2]] = MinOf(ReturnedDeadlines(self[2])) - 2 * Drift]
                      /\ phase' = [phase EXCEPT ![self[2]] = "active"]
                   /\ UNCHANGED << realTime, clock, attemptFence, responses, 
                                   responseUntil, up, grantOwner, grantFence, 
                                   grantUntil, resourceFence, uses >>

RenewBeginner(self) == /\ ValidActive(self[2]) /\ phase[self[2]] = "active"
                       /\ /\ phase' = [phase EXCEPT ![self[2]] = "renewing"]
                          /\ responseUntil' = [responseUntil EXCEPT ![self[2]] = [s \in Server |-> 0]]
                          /\ responses' = [responses EXCEPT ![self[2]] = {}]
                       /\ UNCHANGED << realTime, clock, attemptFence, deadline, 
                                       active, up, grantOwner, grantFence, 
                                       grantUntil, resourceFence, uses >>

RenewGranter(self) == /\ self[2] \in up
                         /\ phase[self[3]] = "renewing"
                         /\ grantOwner[self[2]] = self[3]
                         /\ grantFence[self[2]] = attemptFence[self[3]]
                         /\ clock[self[2]] < grantUntil[self[2]]
                      /\ /\ grantUntil' = [grantUntil EXCEPT ![self[2]] = clock[self[2]] + LeaseSpan]
                         /\ responseUntil' = [responseUntil EXCEPT ![self[3]][self[2]] = clock[self[2]] + LeaseSpan]
                         /\ responses' = [responses EXCEPT ![self[3]] = responses[self[3]] \cup {self[2]}]
                      /\ UNCHANGED << realTime, clock, phase, attemptFence, 
                                      deadline, active, up, grantOwner, 
                                      grantFence, resourceFence, uses >>

RenewFinisher(self) == /\ phase[self[2]] = "renewing"
                          /\ IsQuorum(responses[self[2]])
                          /\ MinOf(ReturnedDeadlines(self[2]))
                                > 2 * Drift + clock[self[2]]
                       /\ /\ deadline' = [deadline EXCEPT ![self[2]] = MinOf(ReturnedDeadlines(self[2])) - 2 * Drift]
                          /\ phase' = [phase EXCEPT ![self[2]] = "active"]
                       /\ UNCHANGED << realTime, clock, attemptFence, 
                                       responses, responseUntil, active, up, 
                                       grantOwner, grantFence, grantUntil, 
                                       resourceFence, uses >>

User(self) == /\ phase[self[2]] \in {"active", "renewing"}
                 /\ self[2] \in active
                 /\ attemptFence[self[2]] >= resourceFence
                 /\ uses[self[2]] < MaxUse
              /\ /\ resourceFence' = attemptFence[self[2]]
                 /\ uses' = [uses EXCEPT ![self[2]] = uses[self[2]] + 1]
              /\ UNCHANGED << realTime, clock, phase, attemptFence, responses, 
                              responseUntil, deadline, active, up, grantOwner, 
                              grantFence, grantUntil >>

Relinquisher(self) == /\ self[2] \in active
                         /\ phase[self[2]] \in {"active", "renewing"}
                      /\ /\ active' = active \ {self[2]}
                         /\ deadline' = [deadline EXCEPT ![self[2]] = 0]
                         /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                         /\ responseUntil' = [responseUntil EXCEPT ![self[2]] = [s \in Server |-> 0]]
                         /\ responses' = [responses EXCEPT ![self[2]] = {}]
                      /\ UNCHANGED << realTime, clock, attemptFence, up, 
                                      grantOwner, grantFence, grantUntil, 
                                      resourceFence, uses >>

Ticker(self) == /\ clock[self[2]] < MaxTime
                   /\ clock[self[2]] + 1 <= realTime + Drift
                /\ clock' = [clock EXCEPT ![self[2]] = clock[self[2]] + 1]
                /\ UNCHANGED << realTime, phase, attemptFence, responses, 
                                responseUntil, deadline, active, up, 
                                grantOwner, grantFence, grantUntil, 
                                resourceFence, uses >>

RealAdvancer(self) == /\ realTime < MaxTime
                         /\ \A a \in Actor : clock[a] + Drift >= realTime + 1
                      /\ realTime' = realTime + 1
                      /\ UNCHANGED << clock, phase, attemptFence, responses, 
                                      responseUntil, deadline, active, up, 
                                      grantOwner, grantFence, grantUntil, 
                                      resourceFence, uses >>

Crasher(self) == /\ self[2] \in up
                 /\ up' = up \ {self[2]}
                 /\ UNCHANGED << realTime, clock, phase, attemptFence, 
                                 responses, responseUntil, deadline, active, 
                                 grantOwner, grantFence, grantUntil, 
                                 resourceFence, uses >>

Recoverer(self) == /\ self[2] \notin up
                   /\ up' = (up \cup {self[2]})
                   /\ UNCHANGED << realTime, clock, phase, attemptFence, 
                                   responses, responseUntil, deadline, active, 
                                   grantOwner, grantFence, grantUntil, 
                                   resourceFence, uses >>

Next == (\E self \in BeginAcquirers: BeginAcquirer(self))
           \/ (\E self \in Granters: Granter(self))
           \/ (\E self \in Activators: Activator(self))
           \/ (\E self \in RenewBeginners: RenewBeginner(self))
           \/ (\E self \in RenewGranters: RenewGranter(self))
           \/ (\E self \in RenewFinishers: RenewFinisher(self))
           \/ (\E self \in Users: User(self))
           \/ (\E self \in Relinquishers: Relinquisher(self))
           \/ (\E self \in Tickers: Ticker(self))
           \/ (\E self \in RealAdvancers: RealAdvancer(self))
           \/ (\E self \in Crashers: Crasher(self))
           \/ (\E self \in Recoverers: Recoverer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Granters : WF_vars(Granter(self))
        /\ \A self \in Activators : WF_vars(Activator(self))
        /\ \A self \in RenewGranters : WF_vars(RenewGranter(self))
        /\ \A self \in RenewFinishers : WF_vars(RenewFinisher(self))

\* END TRANSLATION

BeginAcquire(c, f) ==
    /\ c \in Client
    /\ f \in 1..MaxFence
    /\ BeginAcquirer(<<"begin", c, f>>)

Grant(s, c) ==
    /\ s \in Server
    /\ c \in Client
    /\ Granter(<<"grant", s, c>>)

Activate(c) == c \in Client /\ Activator(<<"activate", c>>)
BeginRenew(c) == c \in Client /\ RenewBeginner(<<"begin-renew", c>>)

RenewGrant(s, c) ==
    /\ s \in Server
    /\ c \in Client
    /\ RenewGranter(<<"renew-grant", s, c>>)

FinishRenew(c) == c \in Client /\ RenewFinisher(<<"finish-renew", c>>)
Use(c) == c \in Client /\ User(<<"use", c>>)
Relinquish(c) == c \in Client /\ Relinquisher(<<"relinquish", c>>)
Tick(a) == a \in Actor /\ Ticker(<<"tick", a>>)
AdvanceReal == RealAdvancer("advance-real")
Crash(s) == s \in Server /\ Crasher(<<"crash", s>>)
Recover(s) == s \in Server /\ Recoverer(<<"recover", s>>)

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
    /\ responseUntil \in [Client -> [Server -> 0..(MaxTime + LeaseSpan)]]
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

Safety ==
    /\ TypeOK
    /\ Cardinality(LiveClients) <= 1
    /\ \A c \in Client : ActiveHasQuorum(c)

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
