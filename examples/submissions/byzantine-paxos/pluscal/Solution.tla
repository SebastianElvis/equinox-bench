----------------------------- MODULE Solution -----------------------------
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

(****************************************************************************
We now give the algorithm.  The basic idea is that the set Good of
real acceptors emulate an execution of the PCon algorithm with
Good as its set of acceptors.  Of course, they must do that
without knowing which of the other processes in ByzAcceptor are real
acceptors and which are fake acceptors.  In addition, they don't know
whether a leader is behaving according to the PCon algorithm or if it
is malicious.

The main idea of the algorithm is that, before performing an action of
the PCon algorithm, a good acceptor determines that this action is
actually enabled in that algorithm.  Since an action is enabled by the
receipt of one or more messages, the acceptor has to determine that
the enabling messages are legal PCon messages.  Because algorithm PCon
allows a 1a message to be sent at any time, the only acceptor action
whose enabling messages must be checked is the Phase2b action.  It is
enabled iff the appropriate 1c message and 2a message are legal.  The
1c message is legal iff the leader has received the necessary 1b
messages.  The acceptor therefore maintains a set of 1b messages that
it knows have been sent, and checks that those 1b messages enable the
sending of the 1c message.

A 2a message is legal in the PCon algorithm iff (i) the corresponding
1c message is legal and (ii) it is the only 2a message that the leader
sends.  In the BPCon algorithm, there are no explicit 2a messages.
They are implicitly sent by the acceptors when they send enough 2av
messages.

We leave unspecified how an acceptor discovers what 1b messages have
been sent.  In the Castro-Liskov algorithm, this is done by having
acceptors relay messages sent by other acceptors.  An acceptor knows
that a 1b message has been sent if it receives it directly or else
receives a copy from a weak Byzantine quorum of acceptors.  A
(non-malicious) leader must determine what 1b messages acceptors know
about so it chooses a value so that a quorum of acceptors will act on
its Phase1c message and cause that value to be chosen.  However, this
is necessary only for liveness, so we ignore this for now.

In other implementations of our algorithm, the leader sends along with
the 1c message a proof that the necessary 1b messages have been sent.
The easiest way to do this is to have acceptors digitally sign their 1b
messages, so a copy of the message proves that it has been sent (by the
acceptor indicated in the message's acc field).  The necessary proofs
can also be constructed using only message authenticators (like the
ones used in the Castro-Liskov algorithm); how this is done is
described elsewhere.

In the abstract algorithm presented here, which we call
BPCon, we do not specify how acceptors learn what 1b
messages have been sent.  We simply introduce a variable knownPromises such
that knownPromises[a] represents the set of 1b messages that (good)
acceptor a knows have been sent, and have an action that
nondeterministically adds sent 1b messages to this set.

--algorithm BPCon {
  (**************************************************************************
The variables:

    maxBal[a]  = Highest ballot in which acceptor a has participated.

    maxVBal[a] = Highest ballot in which acceptor a has cast a vote
                 (sent a 2b message); or -1 if it hasn't cast a vote.

    maxVVal[a] = Value acceptor a has voted for in ballot maxVBal[a],
                  or None if maxVBal[a] = -1.

    relayHistory[a] = A set of records in [val : Value, bal : Ballot]
                 describing the 2av messages that a has sent.  A
                 record is added to this set, and any element with
                 the same val field (and lower bal field) removed
                 when a sends a 2av message.

    knownSent[a] = The set of 1b messages that acceptor a knows have
                   been sent.

    messages = The set of all messages that have been sent.  See the
            discussion of the msgs variable in module PConProof
            to understand our modeling of message passing.
  **************************************************************************)
  variables pcWitness = 0,
            maxBal  = [a \in Good |-> -1],
            maxVBal = [a \in Good |-> -1] ,
            maxVVal = [a \in Good |-> None] ,
            relayHistory = [a \in Good |-> {}],
            knownPromises = [a \in Good |-> {}],
            messages = {}
  define {
    sentMsgs(type, bal) == {m \in messages: m.type = type /\ m.bal = bal}

    KnowsSafeAt(ac, b, v) ==
      (*********************************************************************)
      (* True for an acceptor ac, ballot b, and value v iff the set of 1b  *)
      (* messages in knownPromises[ac] implies that value v is safe at ballot  *)
      (* b in the PaxosConsensus algorithm being emulated by the good      *)
      (* acceptors.  To understand the definition, see the definition of   *)
      (* ShowsSafeAt in module PConProof and recall (a) the meaning of the *)
      (* mCBal and mCVal fields of a 1b message and (b) that the set of    *)
      (* real acceptors in a ByzQuorum forms a quorum of the               *)
      (* PaxosConsensus algorithm.                                         *)
      (*********************************************************************)
      LET S == {m \in knownPromises[ac] : m.bal = b}
      IN  \/ \E BQ \in ByzQuorum :
               \A a \in BQ : \E m \in S : /\ m.acc = a
                                          /\ m.mbal = -1
          \/ \E c \in 0..(b-1):
               /\ \E BQ \in ByzQuorum :
                    \A a \in BQ : \E m \in S : /\ m.acc = a
                                               /\ m.mbal =< c
                                               /\ (m.mbal = c) => (m.mval = v)
               /\ \E WQ \in WeakQuorum :
                    \A a \in WQ :
                      \E m \in S : /\ m.acc = a
                                   /\ \E r \in m.hist : /\ r.bal >= c
                                                        /\ r.val = v
   }

  (*************************************************************************)
  (* We now describe the processes' actions as macros.                     *)
  (*                                                                       *)
  (* The following two macros send a message and a set of messages,        *)
  (* respectively.  These macros are so simple that they're hardly worth   *)
  (* introducing, but they do make the processes a little easier to read.  *)
  (*************************************************************************)
  macro SendMessage(m) { messages := messages \cup {m} }
  macro SendSetOfMessages(S) { messages := messages \cup S }

  (*************************************************************************)
  (* As in the Paxos consensus algorithm, a ballot `self' leader (good or  *)
  (* malicious) can execute a Phase1a ation at any time.                   *)
  (*************************************************************************)
  macro Phase1a() { SendMessage(Msg("1a", self, None, None, -1, None, {})) }

  (*************************************************************************)
  (* The acceptor's Phase1b ation is similar to that of the PaxosConsensus *)
  (* algorithm.                                                            *)
  (*************************************************************************)
  macro Phase1b(b) {
   when (b > maxBal[self]) /\ (sentMsgs("1a", b) # {}) ;
   maxBal[self] := b ;
   SendMessage(Msg("1b", b, None, self, maxVBal[self], maxVVal[self], relayHistory[self]))
   }

  (*************************************************************************)
  (* A good ballot `self' leader can send a phase 1c message for value v   *)
  (* if it knows that the messages in knownPromises[a] for a Quorum of (good)  *)
  (* acceptors imply that they know that v is safe at ballot `self', and   *)
  (* that they can convince any other acceptor that the appropriate 1b     *)
  (* messages have been sent to that it will also know that v is safe at   *)
  (* ballot `self'.                                                        *)
  (*                                                                       *)
  (* A malicious ballot `self' leader can send any phase 1c messages it    *)
  (* wants (including one that a good leader could send).  We prove safety *)
  (* with a Phase1c ation that allows a leader to be malicious.  To prove  *)
  (* liveness, we will have to assume a good leader that sends only        *)
  (* correct 1c messages.                                                  *)
  (*                                                                       *)
  (* As in the PaxosConsensus algorithm, we allow a Phase1c action to send *)
  (* a set of Phase1c messages.  (This is not done in the Castro-Liskov    *)
  (* algorithm, but seems natural in light of the PaxosConsensus           *)
  (* algorithm.)                                                           *)
  (*************************************************************************)
  macro Phase1c() {
    with (v \in Value) {
      SendMessage(Msg("1c", self, v, None, -1, None, {})) }
   }

  (*************************************************************************)
  (* If acceptor `self' receives a ballot b phase 1c message with value v, *)
  (* it relays v in a phase 2av message if                                 *)
  (*                                                                       *)
  (*   - it has not already sent a 2av message in this or a later          *)
  (*     ballot and                                                        *)
  (*                                                                       *)
  (*   - the messages in knownPromises[self] show it that v is safe at b in    *)
  (*     the non-Byzantine Paxos consensus algorithm being emulated.       *)
  (*************************************************************************)
  macro Phase2av(b) {
    when /\ maxBal[self] =< b
         /\ \A r \in relayHistory[self] : r.bal < b ;
            \* We could just as well have used r.bal # b in this condition.
    with (m \in {ms \in sentMsgs("1c", b) : KnowsSafeAt(self, b, ms.val)}) {
       SendMessage(Msg("2av", b, m.val, self, -1, None, {})) ;
       relayHistory[self] :=  {r \in relayHistory[self] : r.val # m.val}
                           \cup {[val |-> m.val, bal |-> b]}
      } ;
    maxBal[self]  := b ;
   }

  (*************************************************************************)
  (* Good `self' can send a phase 2b message with value v if it has    *)
  (* received phase 2av messages from a Byzantine quorum, which implies    *)
  (* that a quorum of good acceptors assert that this is the first 1c      *)
  (* message sent by the leader and that the leader was allowed to send    *)
  (* that message.  It sets maxBal[self], maxVBal[self], and maxVVal[self] *)
  (* as in the non-Byzantine algorithm.                                    *)
  (*************************************************************************)
  macro Phase2b(b) {
    when maxBal[self] =< b ;
    with (v \in {vv \in Value :
                   \E Q \in ByzQuorum :
                      \A aa \in Q :
                         \E m \in sentMsgs("2av", b) : /\ m.val = vv
                                                       /\ m.acc = aa} ) {
        SendMessage(Msg("2b", b, v, self, -1, None, {})) ;
        maxVVal[self] := v ;
      } ;
    maxBal[self] := b ;
    maxVBal[self] := b
   }

  (*************************************************************************)
  (* At any time, an acceptor can learn that some set of 1b messages were  *)
  (* sent (but only if they atually were sent).                            *)
  (*************************************************************************)
  macro LearnsSent(b) {
    with (sender \in ByzAcceptor) {
      when \E m \in sentMsgs("1b", b) : m.acc = sender ;
      knownPromises[self] := knownPromises[self]
        \cup {m \in sentMsgs("1b", b) : m.acc = sender}
     }
   }
  (*************************************************************************)
  (* A malicious acceptor `self' can send any acceptor message indicating  *)
  (* that it is from itself.  Since a malicious acceptor could allow other *)
  (* malicious processes to forge its messages, this action could          *)
  (* represent the sending of the message by any malicious process.        *)
  (*************************************************************************)
  macro FakingGood() {
    with ( m \in { mm \in 1bMessage \cup 2avMessage \cup 2bMessage :
                   mm.acc = self} ) {
         SendMessage(m)
     }
   }

  (*************************************************************************)
  (* We combine these individual actions into a complete algorithm in the  *)
  (* usual way, with separate process declarations for the acceptor,       *)
  (* leader, and fake acceptor processes.                                  *)
  (*************************************************************************)
  process (acceptor \in Good) {
    acc: while (TRUE) {
           with (b \in Ballot) {either Phase1b(b) or Phase2av(b)
                                  or Phase2b(b) or LearnsSent(b)}
    }
   }

  process (leader \in Ballot) {
    ldr: while (TRUE) {
          either Phase1a() or Phase1c()
         }
   }

  process (facceptor \in Faulty) {
     facc : while (TRUE) { FakingGood() }
   }
}

Below is the TLA+ translation, as produced by the translator.  (Some
blank lines have been removed.)
**************************************************************************)
\* BEGIN TRANSLATION
VARIABLES pcWitness, maxBal, maxVBal, maxVVal, relayHistory, knownPromises, 
          messages

(* define statement *)
sentMsgs(type, bal) == {m \in messages: m.type = type /\ m.bal = bal}

KnowsSafeAt(ac, b, v) ==










  LET S == {m \in knownPromises[ac] : m.bal = b}
  IN  \/ \E BQ \in ByzQuorum :
           \A a \in BQ : \E m \in S : /\ m.acc = a
                                      /\ m.mbal = -1
      \/ \E c \in 0..(b-1):
           /\ \E BQ \in ByzQuorum :
                \A a \in BQ : \E m \in S : /\ m.acc = a
                                           /\ m.mbal =< c
                                           /\ (m.mbal = c) => (m.mval = v)
           /\ \E WQ \in WeakQuorum :
                \A a \in WQ :
                  \E m \in S : /\ m.acc = a
                               /\ \E r \in m.hist : /\ r.bal >= c
                                                    /\ r.val = v


vars == << pcWitness, maxBal, maxVBal, maxVVal, relayHistory, knownPromises, 
           messages >>

ProcSet == (Good) \cup (Ballot) \cup (Faulty)

Init == (* Global variables *)
        /\ pcWitness = 0
        /\ maxBal = [a \in Good |-> -1]
        /\ maxVBal = [a \in Good |-> -1]
        /\ maxVVal = [a \in Good |-> None]
        /\ relayHistory = [a \in Good |-> {}]
        /\ knownPromises = [a \in Good |-> {}]
        /\ messages = {}

acceptor(self) == /\ \E b \in Ballot:
                       \/ /\ (b > maxBal[self]) /\ (sentMsgs("1a", b) # {})
                          /\ maxBal' = [maxBal EXCEPT ![self] = b]
                          /\ messages' = (messages \cup {(Msg("1b", b, None, self, maxVBal[self], maxVVal[self], relayHistory[self]))})
                          /\ UNCHANGED <<maxVBal, maxVVal, relayHistory, knownPromises>>
                       \/ /\ /\ maxBal[self] =< b
                             /\ \A r \in relayHistory[self] : r.bal < b
                          /\ \E m \in {ms \in sentMsgs("1c", b) : KnowsSafeAt(self, b, ms.val)}:
                               /\ messages' = (messages \cup {(Msg("2av", b, m.val, self, -1, None, {}))})
                               /\ relayHistory' = [relayHistory EXCEPT ![self] =    {r \in relayHistory[self] : r.val # m.val}
                                                                                 \cup {[val |-> m.val, bal |-> b]}]
                          /\ maxBal' = [maxBal EXCEPT ![self] = b]
                          /\ UNCHANGED <<maxVBal, maxVVal, knownPromises>>
                       \/ /\ maxBal[self] =< b
                          /\ \E v \in {vv \in Value :
                                         \E Q \in ByzQuorum :
                                            \A aa \in Q :
                                               \E m \in sentMsgs("2av", b) : /\ m.val = vv
                                                                             /\ m.acc = aa}:
                               /\ messages' = (messages \cup {(Msg("2b", b, v, self, -1, None, {}))})
                               /\ maxVVal' = [maxVVal EXCEPT ![self] = v]
                          /\ maxBal' = [maxBal EXCEPT ![self] = b]
                          /\ maxVBal' = [maxVBal EXCEPT ![self] = b]
                          /\ UNCHANGED <<relayHistory, knownPromises>>
                       \/ /\ \E sender \in ByzAcceptor:
                               /\ \E m \in sentMsgs("1b", b) : m.acc = sender
                               /\ knownPromises' = [knownPromises EXCEPT ![self] =                      knownPromises[self]
                                                                                   \cup {m \in sentMsgs("1b", b) : m.acc = sender}]
                          /\ UNCHANGED <<maxBal, maxVBal, maxVVal, relayHistory, messages>>
                  /\ UNCHANGED pcWitness

leader(self) == /\ \/ /\ messages' = (messages \cup {(Msg("1a", self, None, None, -1, None, {}))})
                   \/ /\ \E v \in Value:
                           messages' = (messages \cup {(Msg("1c", self, v, None, -1, None, {}))})
                /\ UNCHANGED << pcWitness, maxBal, maxVBal, maxVVal, 
                                relayHistory, knownPromises >>

facceptor(self) == /\ \E m \in { mm \in 1bMessage \cup 2avMessage \cup 2bMessage :
                                 mm.acc = self}:
                        messages' = (messages \cup {m})
                   /\ UNCHANGED << pcWitness, maxBal, maxVBal, maxVVal, 
                                   relayHistory, knownPromises >>

Next == (\E self \in Good: acceptor(self))
           \/ (\E self \in Ballot: leader(self))
           \/ (\E self \in Faulty: facceptor(self))

Spec == Init /\ [][Next]_vars

\* END TRANSLATION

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
