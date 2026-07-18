------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Server, Value, Nil, MaxTerm, MaxLog

Role == {"follower", "candidate", "leader"}
Entry == [term : 1..MaxTerm, value : Value]
ElectionRecord == [term : 1..MaxTerm, leader : Server]
CommitRecord == [index : 1..MaxLog, entry : Entry]

VARIABLES up, term, role, votedFor, log, commitIndex, votes,
          nextIndex, matchIndex, elected, committed

vars == <<up, term, role, votedFor, log, commitIndex, votes,
          nextIndex, matchIndex, elected, committed>>

Quorum(q) == q \subseteq Server /\ 2 * Cardinality(q) > Cardinality(Server)

LastTerm(xlog) == IF Len(xlog) = 0 THEN 0 ELSE xlog[Len(xlog)].term

UpToDate(candidate, voter) ==
    \/ LastTerm(log[candidate]) > LastTerm(log[voter])
    \/ /\ LastTerm(log[candidate]) = LastTerm(log[voter])
       /\ Len(log[candidate]) >= Len(log[voter])

Min2(a, b) == IF a <= b THEN a ELSE b
MaxOf(s) == CHOOSE x \in s : \A y \in s : x >= y

TypeOK ==
    /\ Server # {}
    /\ Value # {}
    /\ Nil \notin Server
    /\ MaxTerm \in Nat \ {0}
    /\ MaxLog \in Nat \ {0}
    /\ up \in [Server -> BOOLEAN]
    /\ term \in [Server -> 0..MaxTerm]
    /\ role \in [Server -> Role]
    /\ votedFor \in [Server -> Server \cup {Nil}]
    /\ log \in [Server -> UNION {[1..n -> Entry] : n \in 0..MaxLog}]
    /\ commitIndex \in [Server -> 0..MaxLog]
    /\ votes \in [Server -> SUBSET Server]
    /\ nextIndex \in [Server -> [Server -> 1..(MaxLog + 1)]]
    /\ matchIndex \in [Server -> [Server -> 0..MaxLog]]
    /\ elected \subseteq ElectionRecord
    /\ committed \subseteq CommitRecord

Init ==
    /\ up = [s \in Server |-> TRUE]
    /\ term = [s \in Server |-> 0]
    /\ role = [s \in Server |-> "follower"]
    /\ votedFor = [s \in Server |-> Nil]
    /\ log = [s \in Server |-> <<>>]
    /\ commitIndex = [s \in Server |-> 0]
    /\ votes = [s \in Server |-> {}]
    /\ nextIndex = [s \in Server |-> [t \in Server |-> 1]]
    /\ matchIndex = [s \in Server |-> [t \in Server |-> 0]]
    /\ elected = {}
    /\ committed = {}

Crash(s) ==
    /\ s \in Server
    /\ up[s]
    /\ up' = [up EXCEPT ![s] = FALSE]
    /\ UNCHANGED <<term, role, votedFor, log, commitIndex, votes,
                   nextIndex, matchIndex, elected, committed>>

Recover(s) ==
    /\ s \in Server
    /\ ~up[s]
    /\ up' = [up EXCEPT ![s] = TRUE]
    /\ role' = [role EXCEPT ![s] = "follower"]
    /\ commitIndex' = [commitIndex EXCEPT ![s] = commitIndex[s]]
    /\ votes' = [votes EXCEPT ![s] = {}]
    /\ nextIndex' = [nextIndex EXCEPT ![s] = [t \in Server |-> 1]]
    /\ matchIndex' = [matchIndex EXCEPT ![s] = [t \in Server |-> 0]]
    /\ UNCHANGED <<term, votedFor, log, elected, committed>>

Timeout(s) ==
    /\ s \in Server
    /\ up[s]
    /\ role[s] \in {"follower", "candidate"}
    /\ term[s] < MaxTerm
    /\ term' = [term EXCEPT ![s] = @ + 1]
    /\ role' = [role EXCEPT ![s] = "candidate"]
    /\ votedFor' = [votedFor EXCEPT ![s] = s]
    /\ votes' = [votes EXCEPT ![s] = {s}]
    /\ UNCHANGED <<up, log, commitIndex, nextIndex, matchIndex,
                   elected, committed>>

GrantVote(c, v) ==
    /\ c \in Server
    /\ v \in Server \ {c}
    /\ up[c] /\ up[v]
    /\ role[c] = "candidate"
    /\ term[c] >= term[v]
    /\ v \notin votes[c]
    /\ UpToDate(c, v)
    /\ term[c] > term[v] \/ votedFor[v] \in {Nil, c}
    /\ term' = [term EXCEPT ![v] = term[c]]
    /\ role' = [role EXCEPT ![v] = "follower"]
    /\ votedFor' = [votedFor EXCEPT ![v] = c]
    /\ votes' = [votes EXCEPT ![c] = @ \cup {v}]
    /\ UNCHANGED <<up, log, commitIndex, nextIndex, matchIndex,
                   elected, committed>>

BecomeLeader(c) ==
    /\ c \in Server
    /\ up[c]
    /\ role[c] = "candidate"
    /\ Quorum(votes[c])
    /\ role' = [role EXCEPT ![c] = "leader"]
    /\ nextIndex' =
         [nextIndex EXCEPT ![c] = [s \in Server |-> Len(log[c]) + 1]]
    /\ matchIndex' =
         [matchIndex EXCEPT ![c] =
            [s \in Server |-> IF s = c THEN Len(log[c]) ELSE 0]]
    /\ elected' =
         elected \cup {[term |-> term[c], leader |-> c]}
    /\ UNCHANGED <<up, term, votedFor, log, commitIndex, votes, committed>>

AppendClient(l, value) ==
    /\ l \in Server
    /\ value \in Value
    /\ up[l]
    /\ role[l] = "leader"
    /\ Len(log[l]) < MaxLog
    /\ LET newLog == Append(log[l], [term |-> term[l], value |-> value])
       IN /\ log' = [log EXCEPT ![l] = newLog]
          /\ matchIndex' =
               [matchIndex EXCEPT ![l][l] = Len(newLog)]
    /\ UNCHANGED <<up, term, role, votedFor, commitIndex, votes,
                   nextIndex, elected, committed>>

PrefixMatches(l, f, n) ==
    \/ n = 1
    \/ /\ n > 1
       /\ Len(log[f]) >= n - 1
       /\ log[f][n - 1] = log[l][n - 1]

Replicate(l, f) ==
    /\ l \in Server
    /\ f \in Server \ {l}
    /\ up[l] /\ up[f]
    /\ role[l] = "leader"
    /\ IF term[f] > term[l]
          THEN
            /\ term' = [term EXCEPT ![l] = term[f]]
            /\ role' = [role EXCEPT ![l] = "follower"]
            /\ votedFor' = [votedFor EXCEPT ![l] = Nil]
            /\ UNCHANGED <<up, log, commitIndex, votes, nextIndex,
                           matchIndex, elected, committed>>
          ELSE
            LET n == nextIndex[l][f]
                adoptedVote ==
                    IF term[f] < term[l] THEN Nil ELSE votedFor[f]
            IN
            /\ term' = [term EXCEPT ![f] = term[l]]
            /\ role' = [role EXCEPT ![f] = "follower"]
            /\ votedFor' = [votedFor EXCEPT ![f] = adoptedVote]
            /\ IF ~PrefixMatches(l, f, n)
                  THEN
                    /\ n > 1
                    /\ nextIndex' =
                         [nextIndex EXCEPT ![l][f] = n - 1]
                    /\ UNCHANGED <<up, log, commitIndex, votes, matchIndex,
                                   elected, committed>>
                  ELSE
                    LET newFollowerLog ==
                            IF n <= Len(log[l])
                              THEN Append(
                                     IF n = 1 THEN <<>>
                                     ELSE SubSeq(log[f], 1, n - 1),
                                     log[l][n])
                              ELSE log[f]
                        matched == Min2(Len(log[l]), n)
                    IN
                    /\ log' = [log EXCEPT ![f] = newFollowerLog]
                    /\ nextIndex' =
                         [nextIndex EXCEPT ![l][f] = matched + 1]
                    /\ matchIndex' =
                         [matchIndex EXCEPT ![l][f] = matched]
                    /\ commitIndex' =
                         [commitIndex EXCEPT ![f] =
                            Min2(commitIndex[l], Len(newFollowerLog))]
                    /\ UNCHANGED <<up, votes, elected, committed>>

MatchedByQuorum(l, index) ==
    Quorum({l} \cup {s \in Server \ {l} : matchIndex[l][s] >= index})

AdvanceCommit(l) ==
    /\ l \in Server
    /\ up[l]
    /\ role[l] = "leader"
    /\ LET eligible ==
             {index \in (commitIndex[l] + 1)..Len(log[l]) :
                /\ MatchedByQuorum(l, index)
                /\ log[l][index].term = term[l]}
       IN
       /\ eligible # {}
       /\ LET newCommit == MaxOf(eligible)
              newlyCommitted ==
                {[index |-> index, entry |-> log[l][index]] :
                   index \in (commitIndex[l] + 1)..newCommit}
          IN /\ commitIndex' =
                   [commitIndex EXCEPT ![l] = newCommit]
             /\ committed' = committed \cup newlyCommitted
    /\ UNCHANGED <<up, term, role, votedFor, log, votes,
                   nextIndex, matchIndex, elected>>

Next ==
    \/ \E s \in Server : Crash(s) \/ Recover(s) \/ Timeout(s)
    \/ \E c, v \in Server : GrantVote(c, v)
    \/ \E c \in Server : BecomeLeader(c)
    \/ \E l \in Server, value \in Value : AppendClient(l, value)
    \/ \E l, f \in Server : Replicate(l, f)
    \/ \E l \in Server : AdvanceCommit(l)

Fairness ==
    /\ \A l, f \in Server : WF_vars(Replicate(l, f))
    /\ \A l \in Server : WF_vars(AdvanceCommit(l))

Spec == Init /\ [][Next]_vars /\ Fairness

ElectionSafety ==
    \A a, b \in elected :
      a.term = b.term => a.leader = b.leader

CommitSafety ==
    \A a, b \in committed :
      a.index = b.index => a.entry = b.entry

CommittedPrefixesFit ==
    \A s \in Server : commitIndex[s] <= Len(log[s])

Safety == ElectionSafety /\ CommitSafety /\ CommittedPrefixesFit

CommitPending(l, q) ==
    /\ up[l]
    /\ role[l] = "leader"
    /\ commitIndex[l] < Len(log[l])
    /\ log[l][Len(log[l])].term = term[l]
    /\ Quorum(q)
    /\ \A s \in q : up[s]

CommitResolved(l, q) ==
    \/ commitIndex[l] = Len(log[l])
    \/ ~up[l]
    \/ role[l] # "leader"
    \/ \E s \in q : ~up[s]

Liveness ==
    \A l \in Server, q \in SUBSET Server :
      CommitPending(l, q) ~> CommitResolved(l, q)

StateConstraint == TRUE

=============================================================================
