------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS N, MaxPhase

Node == 0..(N - 1)
Direction == {"cw", "ccw"}
Status == {"active", "passive", "leader"}
Kind == {"probe", "reply"}

RECURSIVE Pow2(_)
Pow2(k) == IF k = 0 THEN 1 ELSE 2 * Pow2(k - 1)

NextNode(p, d) ==
    IF d = "cw" THEN (p + 1) % N ELSE (p + N - 1) % N

Opposite(d) == IF d = "cw" THEN "ccw" ELSE "cw"

MessageType ==
    [kind : Kind,
     origin : Node,
     round : 0..MaxPhase,
     dir : Direction,
     hops : 0..Pow2(MaxPhase),
     at : Node]

VARIABLES status, phase, awaiting, messages

vars == <<status, phase, awaiting, messages>>

TypeOK ==
    /\ N \in Nat \ {0, 1}
    /\ MaxPhase \in Nat
    /\ status \in [Node -> Status]
    /\ phase \in [Node -> 0..MaxPhase]
    /\ awaiting \in [Node -> SUBSET Direction]
    /\ messages \subseteq MessageType

Init ==
    /\ status = [p \in Node |-> "active"]
    /\ phase = [p \in Node |-> 0]
    /\ awaiting = [p \in Node |-> {}]
    /\ messages = {}

Probe(p, d) ==
    [kind |-> "probe",
     origin |-> p,
     round |-> phase[p],
     dir |-> d,
     hops |-> Pow2(phase[p]) - 1,
     at |-> NextNode(p, d)]

Launch(p) ==
    /\ p \in Node
    /\ status[p] = "active"
    /\ awaiting[p] = {}
    /\ messages' = messages \cup {Probe(p, "cw"), Probe(p, "ccw")}
    /\ awaiting' = [awaiting EXCEPT ![p] = Direction]
    /\ UNCHANGED <<status, phase>>

Suppressible(p, m) ==
    /\ m.kind = "probe"
    /\ m.at = p
    /\ m.origin # p
    /\ status[p] = "active"
    /\ p > m.origin

SuppressProbe(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ Suppressible(p, m)
         /\ messages' = messages \ {m}
         /\ UNCHANGED <<status, phase, awaiting>>

ProcessableProbe(p, m) ==
    /\ m.kind = "probe"
    /\ m.at = p
    /\ m.origin # p
    /\ ~Suppressible(p, m)

ForwardableProbe(p, m) == ProcessableProbe(p, m) /\ m.hops > 0

ForwardProbe(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ ForwardableProbe(p, m)
         /\ LET moved == [m EXCEPT
                            !.at = NextNode(p, m.dir),
                            !.hops = m.hops - 1]
            IN messages' = (messages \ {m}) \cup {moved}
         /\ status' =
              IF m.origin > p /\ status[p] = "active"
              THEN [status EXCEPT ![p] = "passive"]
              ELSE status
         /\ awaiting' =
              IF m.origin > p /\ status[p] = "active"
              THEN [awaiting EXCEPT ![p] = {}]
              ELSE awaiting
         /\ UNCHANGED phase

TurnableProbe(p, m) == ProcessableProbe(p, m) /\ m.hops = 0

TurnProbe(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ TurnableProbe(p, m)
         /\ LET reply == [m EXCEPT
                            !.kind = "reply",
                            !.at = NextNode(p, Opposite(m.dir))]
            IN messages' = (messages \ {m}) \cup {reply}
         /\ status' =
              IF m.origin > p /\ status[p] = "active"
              THEN [status EXCEPT ![p] = "passive"]
              ELSE status
         /\ awaiting' =
              IF m.origin > p /\ status[p] = "active"
              THEN [awaiting EXCEPT ![p] = {}]
              ELSE awaiting
         /\ UNCHANGED phase

ReturningProbe(p, m) ==
    /\ m.kind = "probe"
    /\ m.at = p
    /\ m.origin = p
    /\ status[p] = "active"
    /\ m.round = phase[p]
    /\ m.hops = 0

ReturnProbe(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ ReturningProbe(p, m)
         /\ messages' = messages \ {m}
         /\ status' = [status EXCEPT ![p] = "leader"]
         /\ awaiting' = [awaiting EXCEPT ![p] = {}]
         /\ UNCHANGED phase

ForwardableReply(p, m) ==
    /\ m.kind = "reply"
    /\ m.at = p
    /\ m.origin # p

ForwardReply(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ ForwardableReply(p, m)
         /\ LET moved == [m EXCEPT
                            !.at = NextNode(p, Opposite(m.dir))]
            IN messages' = (messages \ {m}) \cup {moved}
         /\ UNCHANGED <<status, phase, awaiting>>

AcceptableReply(p, m) ==
    /\ m.kind = "reply"
    /\ m.at = p
    /\ m.origin = p
    /\ status[p] = "active"
    /\ m.round = phase[p]
    /\ m.dir \in awaiting[p]
    /\ Cardinality(awaiting[p]) > 1 \/ phase[p] < MaxPhase

AcceptReply(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ AcceptableReply(p, m)
         /\ LET remaining == awaiting[p] \ {m.dir}
            IN /\ messages' = messages \ {m}
               /\ awaiting' = [awaiting EXCEPT ![p] = remaining]
               /\ phase' =
                    IF remaining = {}
                    THEN [phase EXCEPT ![p] = @ + 1]
                    ELSE phase
         /\ UNCHANGED status

DiscardableReply(p, m) ==
    /\ m.kind = "reply"
    /\ m.at = p
    /\ m.origin = p
    /\ \/ status[p] # "active"
       \/ m.round # phase[p]
       \/ m.dir \notin awaiting[p]

DiscardReply(p) ==
    /\ p \in Node
    /\ \E m \in messages :
         /\ DiscardableReply(p, m)
         /\ messages' = messages \ {m}
         /\ UNCHANGED <<status, phase, awaiting>>

Next ==
    \E p \in Node :
      \/ Launch(p)
      \/ SuppressProbe(p)
      \/ ForwardProbe(p)
      \/ TurnProbe(p)
      \/ ReturnProbe(p)
      \/ ForwardReply(p)
      \/ AcceptReply(p)
      \/ DiscardReply(p)

ElectionFairness ==
    \A p \in Node :
      /\ WF_vars(Launch(p))
      /\ WF_vars(SuppressProbe(p))
      /\ WF_vars(ForwardProbe(p))
      /\ WF_vars(TurnProbe(p))
      /\ WF_vars(ReturnProbe(p))
      /\ WF_vars(ForwardReply(p))
      /\ WF_vars(AcceptReply(p))
      /\ WF_vars(DiscardReply(p))

Spec == Init /\ [][Next]_vars /\ ElectionFairness

LeaderSet == {p \in Node : status[p] = "leader"}
Highest == N - 1

WellFormedMessages ==
    \A m \in messages :
      /\ m.round <= MaxPhase
      /\ m.hops <= Pow2(m.round)
      /\ m.kind = "probe" \/ m.hops = 0

Safety ==
    /\ Cardinality(LeaderSet) <= 1
    /\ LeaderSet \subseteq {Highest}
    /\ \A p \in Node :
         status[p] # "active" => awaiting[p] = {}
    /\ WellFormedMessages

Liveness == <> (status[Highest] = "leader")

StateConstraint ==
    /\ Cardinality(messages) <= 2 * N
    /\ \A p \in Node : phase[p] <= MaxPhase

=============================================================================
