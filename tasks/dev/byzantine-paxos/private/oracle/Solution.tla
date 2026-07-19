----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Good, Faulty, Value, MaxBallot, MaxMessages,
          ByzQuorum, WeakQuorum, None

Ballot == 0..MaxBallot
Acceptor == Good \cup Faulty
MsgType == {"1a", "1b", "1c", "2av", "2b"}
RelayRecord == [bal : Ballot, val : Value]
Message == [
  type : MsgType,
  bal  : Ballot,
  val  : Value \cup {None},
  acc  : Acceptor \cup {None},
  mbal : Ballot \cup {-1},
  mval : Value \cup {None},
  hist : SUBSET RelayRecord
]

ASSUME /\ Good \cap Faulty = {}
       /\ None \notin Acceptor \cup Value
       /\ MaxBallot \in Nat
       /\ \A Q \in ByzQuorum : Q \subseteq Acceptor
       /\ \A Q1, Q2 \in ByzQuorum : Q1 \cap Q2 \cap Good # {}
       /\ \A Q \in WeakQuorum : /\ Q \subseteq Acceptor
                                /\ Q \cap Good # {}

VARIABLES maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages, candidateTag, oracleTag

vars == <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages, candidateTag, oracleTag>>

Msg(t, b, v, a, mb, mv, h) ==
  [type |-> t, bal |-> b, val |-> v, acc |-> a,
   mbal |-> mb, mval |-> mv, hist |-> h]

Sent(t, b) == {m \in messages : m.type = t /\ m.bal = b}

PromiseFrom(a, b, s) ==
  {m \in knownPromises[a] :
     m.type = "1b" /\ m.bal = b /\ m.acc = s}

KnowsSafeAt(a, b, v) ==
  \/ \E Q \in ByzQuorum :
       \A s \in Q :
         \E m \in PromiseFrom(a, b, s) : m.mbal = -1
  \/ \E c \in 0..(b-1) :
       /\ \E Q \in ByzQuorum :
            \A s \in Q :
              \E m \in PromiseFrom(a, b, s) :
                /\ m.mbal <= c
                /\ m.mbal = c => m.mval = v
       /\ \E W \in WeakQuorum :
            \A s \in W :
              \E m \in PromiseFrom(a, b, s) :
                \E r \in m.hist : r.bal >= c /\ r.val = v

Init ==
  /\ maxBal = [a \in Good |-> -1]
  /\ maxVBal = [a \in Good |-> -1]
  /\ maxVVal = [a \in Good |-> None]
  /\ relayHistory = [a \in Good |-> {}]
  /\ knownPromises = [a \in Good |-> {}]
  /\ messages = {}
  /\ oracleTag = 0
  /\ candidateTag = 0

Phase1a(b) ==
  /\ b \in Ballot
  /\ messages' = messages \cup {Msg("1a", b, None, None, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>

Phase1b(a, b) ==
  /\ a \in Good
  /\ b \in Ballot
  /\ b > maxBal[a]
  /\ Sent("1a", b) # {}
  /\ maxBal' = [maxBal EXCEPT ![a] = b]
  /\ messages' = messages \cup
       {Msg("1b", b, None, a, maxVBal[a], maxVVal[a], relayHistory[a])}
  /\ UNCHANGED <<maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>

Phase1c(b, v) ==
  /\ b \in Ballot
  /\ v \in Value
  /\ messages' = messages \cup {Msg("1c", b, v, None, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>

Learn1b(a, b, sender) ==
  /\ a \in Good
  /\ b \in Ballot
  /\ sender \in Acceptor
  /\ \E m \in Sent("1b", b) : m.acc = sender
  /\ knownPromises' =
       [knownPromises EXCEPT ![a] =
         @ \cup {m \in Sent("1b", b) : m.acc = sender}]
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, messages, candidateTag, oracleTag>>

Phase2av(a, b, v) ==
  /\ a \in Good
  /\ b \in Ballot
  /\ v \in Value
  /\ maxBal[a] <= b
  /\ \A r \in relayHistory[a] : r.bal < b
  /\ Msg("1c", b, v, None, -1, None, {}) \in messages
  /\ KnowsSafeAt(a, b, v)
  /\ messages' = messages \cup {Msg("2av", b, v, a, -1, None, {})}
  /\ relayHistory' =
       [relayHistory EXCEPT ![a] =
          {r \in @ : r.val # v} \cup {[bal |-> b, val |-> v]}]
  /\ maxBal' = [maxBal EXCEPT ![a] = b]
  /\ UNCHANGED <<maxVBal, maxVVal, knownPromises, candidateTag, oracleTag>>

Phase2b(a, b, v) ==
  /\ a \in Good
  /\ b \in Ballot
  /\ v \in Value
  /\ maxBal[a] <= b
  /\ \E Q \in ByzQuorum :
       \A s \in Q :
         \E m \in Sent("2av", b) : m.acc = s /\ m.val = v
  /\ messages' = messages \cup {Msg("2b", b, v, a, -1, None, {})}
  /\ maxBal' = [maxBal EXCEPT ![a] = b]
  /\ maxVBal' = [maxVBal EXCEPT ![a] = b]
  /\ maxVVal' = [maxVVal EXCEPT ![a] = v]
  /\ UNCHANGED <<relayHistory, knownPromises, candidateTag, oracleTag>>

Fake1b(f, b, mb, mv, h) ==
  /\ f \in Faulty
  /\ b \in Ballot
  /\ mb \in Ballot \cup {-1}
  /\ mv \in Value \cup {None}
  /\ h \in SUBSET RelayRecord
  /\ messages' = messages \cup {Msg("1b", b, None, f, mb, mv, h)}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>

Fake2av(f, b, v) ==
  /\ f \in Faulty /\ b \in Ballot /\ v \in Value
  /\ messages' = messages \cup {Msg("2av", b, v, f, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>

Fake2b(f, b, v) ==
  /\ f \in Faulty /\ b \in Ballot /\ v \in Value
  /\ messages' = messages \cup {Msg("2b", b, v, f, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>

Next ==
  \/ \E b \in Ballot : Phase1a(b)
  \/ \E a \in Good, b \in Ballot : Phase1b(a, b)
  \/ \E b \in Ballot, v \in Value : Phase1c(b, v)
  \/ \E a \in Good, b \in Ballot, s \in Acceptor : Learn1b(a, b, s)
  \/ \E a \in Good, b \in Ballot, v \in Value : Phase2av(a, b, v)
  \/ \E a \in Good, b \in Ballot, v \in Value : Phase2b(a, b, v)
  \/ \E f \in Faulty, b \in Ballot, mb \in Ballot \cup {-1},
        mv \in Value \cup {None}, h \in SUBSET RelayRecord :
       Fake1b(f, b, mb, mv, h)
  \/ \E f \in Faulty, b \in Ballot, v \in Value : Fake2av(f, b, v)
  \/ \E f \in Faulty, b \in Ballot, v \in Value : Fake2b(f, b, v)

Chosen(v) ==
  \E b \in Ballot, Q \in ByzQuorum :
    \A a \in Q :
      \E m \in Sent("2b", b) : m.acc = a /\ m.val = v

ChosenValues == {v \in Value : Chosen(v)}

TypeOK ==
  /\ maxBal \in [Good -> Ballot \cup {-1}]
  /\ maxVBal \in [Good -> Ballot \cup {-1}]
  /\ maxVVal \in [Good -> Value \cup {None}]
  /\ relayHistory \in [Good -> SUBSET RelayRecord]
  /\ knownPromises \in [Good -> SUBSET Message]
  /\ messages \subseteq Message
  /\ \A a \in Good : maxVBal[a] <= maxBal[a]
  /\ \A a \in Good : (maxVBal[a] = -1) <=> (maxVVal[a] = None)

Agreement == Cardinality(ChosenValues) <= 1
Safety == TypeOK /\ Agreement
StateConstraint == Cardinality(messages) <= MaxMessages
Spec == Init /\ [][Next]_vars
=============================================================================
