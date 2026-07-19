------------------------------ MODULE Check ------------------------------
EXTENDS Solution

Obs == <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages>>

HiddenBallot == 0..MaxBallot
HiddenAcceptor == Good \cup Faulty
HiddenRelayRecord == [bal : HiddenBallot, val : Value]
HiddenMessage == [
  type : {"1a", "1b", "1c", "2av", "2b"},
  bal : HiddenBallot,
  val : Value \cup {None},
  acc : HiddenAcceptor \cup {None},
  mbal : HiddenBallot \cup {-1},
  mval : Value \cup {None},
  hist : SUBSET HiddenRelayRecord
]
HiddenSent(t, b) == {m \in messages : m.type = t /\ m.bal = b}
HiddenChosen(v) ==
  \E b \in HiddenBallot, Q \in ByzQuorum :
    \A a \in Q :
      \E m \in HiddenSent("2b", b) : m.acc = a /\ m.val = v
HiddenChosenValues == {v \in Value : HiddenChosen(v)}

HiddenType ==
  /\ maxBal \in [Good -> HiddenBallot \cup {-1}]
  /\ maxVBal \in [Good -> HiddenBallot \cup {-1}]
  /\ maxVVal \in [Good -> Value \cup {None}]
  /\ relayHistory \in [Good -> SUBSET HiddenRelayRecord]
  /\ knownPromises \in [Good -> SUBSET HiddenMessage]
  /\ messages \subseteq HiddenMessage

HiddenQuorums ==
  /\ \A Q \in ByzQuorum : Q \subseteq HiddenAcceptor
  /\ \A Q,R \in ByzQuorum : Q \cap R \cap Good # {}
  /\ \A W \in WeakQuorum : W \subseteq HiddenAcceptor /\ W \cap Good # {}

HiddenSafety ==
  /\ HiddenType
  /\ HiddenQuorums
  /\ Cardinality(HiddenChosenValues) <= 1
  /\ \A a \in Good : maxVBal[a] <= maxBal[a]
  /\ \A a \in Good : (maxVBal[a] = -1) <=> (maxVVal[a] = None)

NoPrepare == \A m \in messages : m.type # "1a"
NoGoodPromise == \A m \in messages : m.type # "1b" \/ m.acc \notin Good
NoProposal == \A m \in messages : m.type # "1c"
NoKnowledge == \A a \in Good : knownPromises[a] = {}
NoGoodRelay == \A m \in messages : m.type # "2av" \/ m.acc \notin Good
NoGoodVote == \A m \in messages : m.type # "2b" \/ m.acc \notin Good
NoFakePromise == \A m \in messages : m.type # "1b" \/ m.acc \notin Faulty
NoFakeRelay == \A m \in messages : m.type # "2av" \/ m.acc \notin Faulty
NoFakeVote == \A m \in messages : m.type # "2b" \/ m.acc \notin Faulty
=============================================================================
