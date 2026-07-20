------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Node, Faulty, Sender, T
Correct == Node \ Faulty
N == Cardinality(Node)
Recipients == SUBSET Node
Echoers == Node
Receivers == {<<r, c, s>> : r \in Node, c \in Node, s \in Node}
GenuineReceivers == {<<"genuine", r, s>> : r \in Correct, s \in Correct}
Deliverers == Node

(*
--algorithm ForgeableEcho {
variables
  started = FALSE,
  initSeen = {},
  sentEcho = {},
  received = [p \in Node |-> {}],
  forged = [p \in Node |-> {}],
  delivered = {};

define {
  TypeOK ==
      /\ Node # {}
      /\ Faulty \subseteq Node
      /\ Sender \in Node
      /\ T \in Nat
      /\ Cardinality(Faulty) <= T
      /\ 3 * T < N
      /\ started \in BOOLEAN
      /\ initSeen \subseteq Correct
      /\ sentEcho \subseteq Correct
      /\ received \in [Node -> SUBSET Node]
      /\ forged \in [Node -> SUBSET Node]
      /\ \A p \in Node : forged[p] \subseteq received[p]
      /\ delivered \subseteq Correct

  Safety ==
      /\ TypeOK
      /\ \A p \in Node : forged[p] \subseteq received[p]

  Liveness ==
      (started /\ Sender \in Correct) ~> (Correct \subseteq delivered)

  StateConstraint ==
      Cardinality({<<p, c>> \in Correct \X Node : c \in forged[p]}) <= 2
}

process (PCBroadcaster \in Recipients) {
PCBroadcast:
  while (TRUE) {
    await /\ ~started
          /\ self \subseteq Correct
          /\ IF Sender \in Correct THEN self = Correct ELSE TRUE;
    started := TRUE ||
    initSeen := self;
  };
}

fair process (PCEchoer \in Echoers) {
PCSendEcho:
  while (TRUE) {
    await /\ self \in Correct
          /\ self \notin sentEcho
          /\ (self \in initSeen
              \/ Cardinality(received[self]) >= N - 2 * T);
    sentEcho := sentEcho \cup {self};
  };
}

process (PCReceiver \in Receivers) {
PCReceiveEcho:
  while (TRUE) {
    await /\ self[1] \in Correct
          /\ self[2] \in Node
          /\ self[3] \in Node
          /\ self[2] \notin received[self[1]]
          /\ (/\ self[3] \in Correct
                /\ self[3] = self[2]
                /\ self[3] \in sentEcho
              \/ self[3] \in Faulty);
    received[self[1]] := received[self[1]] \cup {self[2]};
    if (self[3] \in Faulty) {
      forged[self[1]] := forged[self[1]] \cup {self[2]};
    };
  };
}

\* This auxiliary fair process duplicates only genuine correct-source receipt.
\* Its projected update is exactly PCReceiveEcho(r,s,s); faulty injections stay
\* nonfair because they exist only in PCReceiver.
fair process (PCGenuineReceiver \in GenuineReceivers) {
PCReceiveGenuine:
  while (TRUE) {
    await /\ self[3] \notin received[self[2]]
          /\ self[3] \in sentEcho;
    received[self[2]] := received[self[2]] \cup {self[3]};
  };
}

fair process (PCDeliverer \in Deliverers) {
PCDeliver:
  while (TRUE) {
    await /\ self \in Correct
          /\ self \notin delivered
          /\ Cardinality(received[self]) >= N - T;
    delivered := delivered \cup {self};
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES started, initSeen, sentEcho, received, forged, delivered

(* define statement *)
TypeOK ==
    /\ Node # {}
    /\ Faulty \subseteq Node
    /\ Sender \in Node
    /\ T \in Nat
    /\ Cardinality(Faulty) <= T
    /\ 3 * T < N
    /\ started \in BOOLEAN
    /\ initSeen \subseteq Correct
    /\ sentEcho \subseteq Correct
    /\ received \in [Node -> SUBSET Node]
    /\ forged \in [Node -> SUBSET Node]
    /\ \A p \in Node : forged[p] \subseteq received[p]
    /\ delivered \subseteq Correct

Safety ==
    /\ TypeOK
    /\ \A p \in Node : forged[p] \subseteq received[p]

Liveness ==
    (started /\ Sender \in Correct) ~> (Correct \subseteq delivered)

StateConstraint ==
    Cardinality({<<p, c>> \in Correct \X Node : c \in forged[p]}) <= 2


vars == << started, initSeen, sentEcho, received, forged, delivered >>

ProcSet == (Recipients) \cup (Echoers) \cup (Receivers) \cup (GenuineReceivers) \cup (Deliverers)

Init == (* Global variables *)
        /\ started = FALSE
        /\ initSeen = {}
        /\ sentEcho = {}
        /\ received = [p \in Node |-> {}]
        /\ forged = [p \in Node |-> {}]
        /\ delivered = {}

PCBroadcaster(self) == /\ /\ ~started
                          /\ self \subseteq Correct
                          /\ IF Sender \in Correct THEN self = Correct ELSE TRUE
                       /\ /\ initSeen' = self
                          /\ started' = TRUE
                       /\ UNCHANGED << sentEcho, received, forged, delivered >>

PCEchoer(self) == /\ /\ self \in Correct
                     /\ self \notin sentEcho
                     /\ (self \in initSeen
                         \/ Cardinality(received[self]) >= N - 2 * T)
                  /\ sentEcho' = (sentEcho \cup {self})
                  /\ UNCHANGED << started, initSeen, received, forged, 
                                  delivered >>

PCReceiver(self) == /\ /\ self[1] \in Correct
                       /\ self[2] \in Node
                       /\ self[3] \in Node
                       /\ self[2] \notin received[self[1]]
                       /\ (/\ self[3] \in Correct
                             /\ self[3] = self[2]
                             /\ self[3] \in sentEcho
                           \/ self[3] \in Faulty)
                    /\ received' = [received EXCEPT ![self[1]] = received[self[1]] \cup {self[2]}]
                    /\ IF self[3] \in Faulty
                          THEN /\ forged' = [forged EXCEPT ![self[1]] = forged[self[1]] \cup {self[2]}]
                          ELSE /\ TRUE
                               /\ UNCHANGED forged
                    /\ UNCHANGED << started, initSeen, sentEcho, delivered >>

PCGenuineReceiver(self) == /\ /\ self[3] \notin received[self[2]]
                              /\ self[3] \in sentEcho
                           /\ received' = [received EXCEPT ![self[2]] = received[self[2]] \cup {self[3]}]
                           /\ UNCHANGED << started, initSeen, sentEcho, forged, 
                                           delivered >>

PCDeliverer(self) == /\ /\ self \in Correct
                        /\ self \notin delivered
                        /\ Cardinality(received[self]) >= N - T
                     /\ delivered' = (delivered \cup {self})
                     /\ UNCHANGED << started, initSeen, sentEcho, received, 
                                     forged >>

Next == (\E self \in Recipients: PCBroadcaster(self))
           \/ (\E self \in Echoers: PCEchoer(self))
           \/ (\E self \in Receivers: PCReceiver(self))
           \/ (\E self \in GenuineReceivers: PCGenuineReceiver(self))
           \/ (\E self \in Deliverers: PCDeliverer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Echoers : WF_vars(PCEchoer(self))
        /\ \A self \in GenuineReceivers : WF_vars(PCGenuineReceiver(self))
        /\ \A self \in Deliverers : WF_vars(PCDeliverer(self))

\* END TRANSLATION

Broadcast(recipients) == PCBroadcaster(recipients)
SendEcho(p) == PCEchoer(p)
ReceiveEcho(receiver, claimed, source) ==
    PCReceiver(<<receiver, claimed, source>>)
Deliver(p) == PCDeliverer(p)

=============================================================================
