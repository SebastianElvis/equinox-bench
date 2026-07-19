#!/usr/bin/env python3
"""Build the genuine PlusCal golden from the pinned BPCon artifact."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "docs/related-work/2011-lamport-byzantine-paxos-BPConProof.MIT.tla"
OUT = ROOT / "examples/submissions/byzantine-paxos/pluscal/Solution.tla"

text = SRC.read_text(encoding="utf-8")
algorithm = text[text.index("(****************************************************************************\nWe now give the algorithm."):]
algorithm = algorithm[:algorithm.index("\\* END TRANSLATION") + len("\\* END TRANSLATION")]

prefix = r"""----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Value, MaxBallot, MaxMessages, Good, Faulty, ByzQuorum, WeakQuorum, None

Ballot == 0..MaxBallot
ByzAcceptor == Good \cup Faulty

ASSUME /\ Good \cap Faulty = {}
       /\ None \notin ByzAcceptor \cup Value
       /\ MaxBallot \in Nat
       /\ \A Q \in ByzQuorum : Q \subseteq ByzAcceptor
       /\ \A Q1, Q2 \in ByzQuorum : Q1 \cap Q2 \cap Good # {}
       /\ \A Q \in WeakQuorum : /\ Q \subseteq ByzAcceptor
                                /\ Q \cap Good # {}

RelayRecord == [val : Value, bal : Ballot]
MsgType == {"1a", "1b", "1c", "2av", "2b"}
RawMessage == [type : MsgType, bal : Ballot, val : Value \cup {None},
  acc : ByzAcceptor \cup {None}, mbal : Ballot \cup {-1},
  mval : Value \cup {None}, hist : SUBSET RelayRecord]
Msg(t, b, v, a, mb, mv, h) ==
  [type |-> t, bal |-> b, val |-> v, acc |-> a,
   mbal |-> mb, mval |-> mv, hist |-> h]
1aMessage == {Msg("1a", b, None, None, -1, None, {}) : b \in Ballot}
1bMessage == {Msg("1b", b, None, a, mb, mv, h) :
  b \in Ballot, a \in ByzAcceptor, mb \in Ballot \cup {-1},
  mv \in Value \cup {None}, h \in SUBSET RelayRecord}
1cMessage == {Msg("1c", b, v, None, -1, None, {}) :
  b \in Ballot, v \in Value}
2avMessage == {Msg("2av", b, v, a, -1, None, {}) :
  b \in Ballot, v \in Value, a \in ByzAcceptor}
2bMessage == {Msg("2b", b, v, a, -1, None, {}) :
  b \in Ballot, v \in Value, a \in ByzAcceptor}
BMessage == 1aMessage \cup 1bMessage \cup 1cMessage \cup 2avMessage \cup 2bMessage
Message == RawMessage
Acceptor == ByzAcceptor
ProposalMessages(b) == {Msg("1c", b, v, None, -1, None, {}) : v \in Value}

"""

algorithm = algorithm.replace("Acceptor", "Good")
algorithm = algorithm.replace("FakeGood", "Faulty")
algorithm = algorithm.replace("ByzGood", "ByzAcceptor")
algorithm = algorithm.replace("2avSent", "relayHistory")
algorithm = algorithm.replace("knowsSent", "knownPromises")
algorithm = algorithm.replace("bmsgs", "messages")
algorithm = algorithm.replace("m2av", "hist")
algorithm = algorithm.replace(
    "variables maxBal  =",
    "variables pcWitness = 0,\n            maxBal  =",
    1,
)
algorithm = algorithm.replace(
    '[type |-> "1a", bal |-> self]',
    'Msg("1a", self, None, None, -1, None, {})',
)
algorithm = algorithm.replace(
    '[type |-> "1b", bal |-> b, acc |-> self, hist |-> relayHistory[self],\n'
    '                mbal |-> maxVBal[self], mval |-> maxVVal[self]]',
    'Msg("1b", b, None, self, maxVBal[self], maxVVal[self], relayHistory[self])',
)
algorithm = algorithm.replace(
    'SUBSET [type : {"1c"}, bal : {self}, val : Value]',
    'SUBSET ProposalMessages(self)',
)
algorithm = algorithm.replace(
    '[type |-> "2av", bal |-> b, val |-> m.val, acc |-> self]',
    'Msg("2av", b, m.val, self, -1, None, {})',
)
algorithm = algorithm.replace(
    '[type |-> "2b", acc |-> self, bal |-> b, val |-> v]',
    'Msg("2b", b, v, self, -1, None, {})',
)
algorithm = algorithm.replace(
    """macro Phase1c() {
    with (S \\in SUBSET ProposalMessages(self)) {
      SendSetOfMessages(S) }
   }""",
    """macro Phase1c() {
    with (v \\in Value) {
      SendMessage(Msg("1c", self, v, None, -1, None, {})) }
   }""",
)
algorithm = algorithm.replace(
    """macro LearnsSent(b) {
    with (S \\in SUBSET sentMsgs("1b", b)) {
       knownPromises[self] := knownPromises[self] \\cup S
     }
   }""",
    """macro LearnsSent(b) {
    with (sender \\in ByzAcceptor) {
      when \\E m \\in sentMsgs("1b", b) : m.acc = sender ;
      knownPromises[self] := knownPromises[self]
        \\cup {m \\in sentMsgs("1b", b) : m.acc = sender}
     }
   }""",
)

suffix = r"""

Phase1a(b) ==
  /\ b \in Ballot
  /\ messages' = messages \cup {Msg("1a", b, None, None, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, pcWitness>>

Phase1b(a, b) ==
  /\ a \in Good /\ b \in Ballot
  /\ b > maxBal[a] /\ sentMsgs("1a", b) # {}
  /\ maxBal' = [maxBal EXCEPT ![a] = b]
  /\ messages' = messages \cup
       {Msg("1b", b, None, a, maxVBal[a], maxVVal[a], relayHistory[a])}
  /\ UNCHANGED <<maxVBal, maxVVal, relayHistory, knownPromises, pcWitness>>

Phase1c(b, v) ==
  /\ b \in Ballot /\ v \in Value
  /\ messages' = messages \cup {Msg("1c", b, v, None, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, pcWitness>>

Learn1b(a, b, sender) ==
  /\ a \in Good /\ b \in Ballot /\ sender \in ByzAcceptor
  /\ \E m \in sentMsgs("1b", b) : m.acc = sender
  /\ knownPromises' = [knownPromises EXCEPT
       ![a] = @ \cup {m \in sentMsgs("1b", b) : m.acc = sender}]
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, messages, pcWitness>>

Phase2av(a, b, v) ==
  /\ a \in Good /\ b \in Ballot /\ v \in Value
  /\ maxBal[a] <= b
  /\ \A r \in relayHistory[a] : r.bal < b
  /\ Msg("1c", b, v, None, -1, None, {}) \in messages
  /\ KnowsSafeAt(a, b, v)
  /\ messages' = messages \cup {Msg("2av", b, v, a, -1, None, {})}
  /\ relayHistory' = [relayHistory EXCEPT ![a] =
       {r \in @ : r.val # v} \cup {[val |-> v, bal |-> b]}]
  /\ maxBal' = [maxBal EXCEPT ![a] = b]
  /\ UNCHANGED <<maxVBal, maxVVal, knownPromises, pcWitness>>

Phase2b(a, b, v) ==
  /\ a \in Good /\ b \in Ballot /\ v \in Value /\ maxBal[a] <= b
  /\ \E Q \in ByzQuorum :
       \A s \in Q : \E m \in sentMsgs("2av", b) :
         m.acc = s /\ m.val = v
  /\ messages' = messages \cup {Msg("2b", b, v, a, -1, None, {})}
  /\ maxBal' = [maxBal EXCEPT ![a] = b]
  /\ maxVBal' = [maxVBal EXCEPT ![a] = b]
  /\ maxVVal' = [maxVVal EXCEPT ![a] = v]
  /\ UNCHANGED <<relayHistory, knownPromises, pcWitness>>

Fake1b(f, b, mb, mv, h) ==
  /\ f \in Faulty /\ b \in Ballot /\ mb \in Ballot \cup {-1}
  /\ mv \in Value \cup {None} /\ h \in SUBSET RelayRecord
  /\ messages' = messages \cup {Msg("1b", b, None, f, mb, mv, h)}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, pcWitness>>

Fake2av(f, b, v) ==
  /\ f \in Faulty /\ b \in Ballot /\ v \in Value
  /\ messages' = messages \cup {Msg("2av", b, v, f, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, pcWitness>>

Fake2b(f, b, v) ==
  /\ f \in Faulty /\ b \in Ballot /\ v \in Value
  /\ messages' = messages \cup {Msg("2b", b, v, f, -1, None, {})}
  /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, pcWitness>>

Chosen(v) ==
  \E b \in Ballot, Q \in ByzQuorum :
    \A a \in Q :
      \E m \in sentMsgs("2b", b) : m.acc = a /\ m.val = v

ChosenValues == {v \in Value : Chosen(v)}

TypeOK ==
  /\ maxBal \in [Good -> Ballot \cup {-1}]
  /\ maxVBal \in [Good -> Ballot \cup {-1}]
  /\ maxVVal \in [Good -> Value \cup {None}]
  /\ relayHistory \in [Good -> SUBSET RelayRecord]
  /\ knownPromises \in [Good -> SUBSET BMessage]
  /\ messages \subseteq BMessage
  /\ \A a \in Good : maxVBal[a] <= maxBal[a]

Safety == TypeOK /\ Cardinality({v \in Value : Chosen(v)}) <= 1
StateConstraint == Cardinality(messages) <= MaxMessages
=============================================================================
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(prefix + algorithm + suffix, encoding="utf-8")

cfg = """CONSTANTS
  Good = {g1}
  Faulty = {f1}
  Value = {v1}
  MaxBallot = 0
  MaxMessages = 4
  ByzQuorum = {{g1, f1}}
  WeakQuorum = {{g1}}
  None = None
INVARIANTS TypeOK Safety
CONSTRAINT StateConstraint
"""
(OUT.parent / "Solution.cfg").write_text(cfg, encoding="utf-8")
(OUT.parent / "submission.json").write_text(json.dumps({
    "schema_version": "1.0", "entry_module": "Solution", "mode": "pluscal",
    "configurations": ["Solution.cfg"], "auxiliary_files": [],
}, indent=2) + "\n", encoding="utf-8")

direct = ROOT / "tasks/dev/byzantine-paxos/oracle/Solution.tla"
golden = ROOT / "examples/submissions/byzantine-paxos/golden"
golden.mkdir(parents=True, exist_ok=True)
shutil.copy2(direct, golden / "Solution.tla")
(golden / "Solution.cfg").write_text("SPECIFICATION Spec\n" + cfg, encoding="utf-8")
(golden / "submission.json").write_text(json.dumps({
    "schema_version": "1.0", "entry_module": "Solution", "mode": "tla",
    "configurations": ["Solution.cfg"], "auxiliary_files": [],
}, indent=2) + "\n", encoding="utf-8")

private_oracle = ROOT / "tasks/dev/byzantine-paxos/private/oracle/Solution.tla"
private_oracle.parent.mkdir(parents=True, exist_ok=True)
oracle_text = direct.read_text(encoding="utf-8")
oracle_text = oracle_text.replace(
    "VARIABLES maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages, candidateTag",
    "VARIABLES maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages, candidateTag, oracleTag",
    1,
)
oracle_text = oracle_text.replace(
    "vars == <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages, candidateTag>>",
    "vars == <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, messages, candidateTag, oracleTag>>",
    1,
)
oracle_text = oracle_text.replace("  /\\ messages = {}\n", "  /\\ messages = {}\n  /\\ oracleTag = 0\n", 1)
oracle_text = oracle_text.replace(
    "UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag>>",
    "UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>",
)
oracle_text = oracle_text.replace(
    "UNCHANGED <<maxVBal, maxVVal, relayHistory, knownPromises, candidateTag>>",
    "UNCHANGED <<maxVBal, maxVVal, relayHistory, knownPromises, candidateTag, oracleTag>>",
)
oracle_text = oracle_text.replace(
    "UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, messages, candidateTag>>",
    "UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, messages, candidateTag, oracleTag>>",
)
oracle_text = oracle_text.replace(
    "UNCHANGED <<maxVBal, maxVVal, knownPromises, candidateTag>>",
    "UNCHANGED <<maxVBal, maxVVal, knownPromises, candidateTag, oracleTag>>",
)
oracle_text = oracle_text.replace(
    "UNCHANGED <<relayHistory, knownPromises, candidateTag>>",
    "UNCHANGED <<relayHistory, knownPromises, candidateTag, oracleTag>>",
)
private_oracle.write_text(oracle_text, encoding="utf-8")
