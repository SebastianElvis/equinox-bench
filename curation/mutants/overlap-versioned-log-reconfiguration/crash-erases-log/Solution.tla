----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

SeqOps == INSTANCE Sequences
Seq(A) == SeqOps!Seq(A)
Len(s) == SeqOps!Len(s)
SubSeq(s, a, b) == SeqOps!SubSeq(s, a, b)
SeqAppend(s, e) == SeqOps!Append(s, e)

CONSTANTS Node, Value, InitialMembers, MaxTerm, MaxConfig, MaxLog, MaxFaults

VARIABLES up, faultsUsed, term, role, log, members, configVersion, configTerm,
          committed

vars == <<up, faultsUsed, term, role, log, members, configVersion, configTerm,
          committed>>

EntryType == [term : 1..MaxTerm, value : Value]
CommitType == [index : 1..MaxLog, term : 1..MaxTerm, value : Value]

Quorums(S) == {Q \in SUBSET S : Cardinality(Q) * 2 > Cardinality(S)}
Prefix(a, b) == Len(a) <= Len(b) /\ a = SubSeq(b, 1, Len(a))
LastTerm(s) == IF Len(s) = 0 THEN 0 ELSE s[Len(s)].term

LogAtLeast(a, b) ==
    \/ LastTerm(a) > LastTerm(b)
    \/ /\ LastTerm(a) = LastTerm(b)
       /\ Len(a) >= Len(b)

ConfigAtLeast(a, b) ==
    \/ configTerm[a] > configTerm[b]
    \/ /\ configTerm[a] = configTerm[b]
       /\ configVersion[a] >= configVersion[b]

ConfigNewer(a, b) ==
    \/ configTerm[a] > configTerm[b]
    \/ /\ configTerm[a] = configTerm[b]
       /\ configVersion[a] > configVersion[b]

Contains(n, c) ==
    Len(log[n]) >= c.index
    /\ log[n][c.index] = [term |-> c.term, value |-> c.value]

ConfigQuorumCheck(n) ==
    \E Q \in Quorums(members[n]) :
      /\ Q \subseteq up
      /\ \A q \in Q :
           configTerm[q] = configTerm[n]
           /\ configVersion[q] = configVersion[n]

TermQuorumCheck(n) ==
    \E Q \in Quorums(members[n]) :
      /\ Q \subseteq up
      /\ \A q \in Q : term[q] = term[n]

AllQuorumsOverlap(a, b) ==
    \A qa \in Quorums(a), qb \in Quorums(b) : qa \cap qb # {}

OplogCommitment(n) ==
    \A c \in committed :
      c.term = term[n] =>
        \E Q \in Quorums(members[n]) :
          /\ Q \subseteq up
          /\ \A q \in Q : term[q] = term[n] /\ Contains(q, c)

Init ==
    /\ up = Node
    /\ faultsUsed = 0
    /\ term = [n \in Node |-> 0]
    /\ role = [n \in Node |-> "follower"]
    /\ log = [n \in Node |-> <<>>]
    /\ members = [n \in Node |-> InitialMembers]
    /\ configVersion = [n \in Node |-> 1]
    /\ configTerm = [n \in Node |-> 0]
    /\ committed = {}

Elect(candidate, voters) ==
    LET newTerm == term[candidate] + 1 IN
    /\ candidate \in up
    /\ candidate \in members[candidate]
    /\ newTerm \in 1..MaxTerm
    /\ voters \in Quorums(members[candidate])
    /\ candidate \in voters
    /\ voters \subseteq up
    /\ \A v \in voters :
         /\ term[v] < newTerm
         /\ ConfigAtLeast(candidate, v)
         /\ LogAtLeast(log[candidate], log[v])
    /\ term' = [n \in Node |-> IF n \in voters THEN newTerm ELSE term[n]]
    /\ role' = [n \in Node |->
          IF n = candidate THEN "leader"
          ELSE IF n \in voters THEN "follower" ELSE role[n]]
    /\ configTerm' = [configTerm EXCEPT ![candidate] = newTerm]
    /\ UNCHANGED <<up, faultsUsed, log, members, configVersion, committed>>

AppendEntry(leader, value) ==
    /\ leader \in up
    /\ role[leader] = "leader"
    /\ term[leader] \in 1..MaxTerm
    /\ Len(log[leader]) < MaxLog
    /\ value \in Value
    /\ log' = [log EXCEPT ![leader] =
         SeqAppend(@, [term |-> term[leader], value |-> value])]
    /\ UNCHANGED <<up, faultsUsed, term, role, members, configVersion,
                   configTerm, committed>>

Replicate(leader, follower) ==
    /\ leader # follower
    /\ {leader, follower} \subseteq up
    /\ role[leader] = "leader"
    /\ role[follower] = "follower"
    /\ term[follower] = term[leader]
    /\ Prefix(log[follower], log[leader])
    /\ Len(log[follower]) < Len(log[leader])
    /\ log' = [log EXCEPT ![follower] =
         SeqAppend(@, log[leader][Len(log[follower]) + 1])]
    /\ UNCHANGED <<up, faultsUsed, term, role, members, configVersion,
                   configTerm, committed>>

Rollback(follower, source) ==
    /\ follower # source
    /\ {follower, source} \subseteq up
    /\ role[source] = "leader"
    /\ role[follower] = "follower"
    /\ term[follower] = term[source]
    /\ Len(log[follower]) > 0
    /\ ~Prefix(log[follower], log[source])
    /\ log' = [log EXCEPT ![follower] =
         SubSeq(@, 1, Len(@) - 1)]
    /\ UNCHANGED <<up, faultsUsed, term, role, members, configVersion,
                   configTerm, committed>>

Commit(leader, voters) ==
    LET i == Len(log[leader]) IN
    /\ leader \in up
    /\ role[leader] = "leader"
    /\ i \in 1..MaxLog
    /\ log[leader][i].term = term[leader]
    /\ voters \in Quorums(members[leader])
    /\ voters \subseteq up
    /\ \A v \in voters :
         /\ term[v] = term[leader]
         /\ Len(log[v]) >= i
         /\ log[v][i] = log[leader][i]
    /\ [index |-> i,
        term |-> log[leader][i].term,
        value |-> log[leader][i].value] \notin committed
    /\ committed' = committed \cup
         {[index |-> i,
           term |-> log[leader][i].term,
           value |-> log[leader][i].value]}
    /\ UNCHANGED <<up, faultsUsed, term, role, log, members, configVersion,
                   configTerm>>

Reconfigure(leader, newMembers) ==
    /\ leader \in up
    /\ role[leader] = "leader"
    /\ newMembers \in SUBSET Node
    /\ newMembers # {}
    /\ leader \in newMembers
    /\ configVersion[leader] < MaxConfig
    /\ ConfigQuorumCheck(leader)
    /\ TermQuorumCheck(leader)
    /\ AllQuorumsOverlap(members[leader], newMembers)
    /\ OplogCommitment(leader)
    /\ members' = [members EXCEPT ![leader] = newMembers]
    /\ configVersion' = [configVersion EXCEPT ![leader] = @ + 1]
    /\ configTerm' = [configTerm EXCEPT ![leader] = term[leader]]
    /\ UNCHANGED <<up, faultsUsed, term, role, log, committed>>

InstallConfig(source, destination) ==
    /\ source # destination
    /\ {source, destination} \subseteq up
    /\ role[destination] = "follower"
    /\ ConfigNewer(source, destination)
    /\ members' = [members EXCEPT ![destination] = members[source]]
    /\ configVersion' =
         [configVersion EXCEPT ![destination] = configVersion[source]]
    /\ configTerm' = [configTerm EXCEPT ![destination] = configTerm[source]]
    /\ UNCHANGED <<up, faultsUsed, term, role, log, committed>>

ObserveTerm(source, destination) ==
    /\ source # destination
    /\ {source, destination} \subseteq up
    /\ term[source] > term[destination]
    /\ term' = [term EXCEPT ![destination] = term[source]]
    /\ role' = [role EXCEPT ![destination] = "follower"]
    /\ UNCHANGED <<up, faultsUsed, log, members, configVersion, configTerm,
                   committed>>

Crash(node) ==
    /\ node \in up
    /\ faultsUsed < MaxFaults
    /\ up' = up \ {node}
    /\ faultsUsed' = faultsUsed + 1
    /\ role' = [role EXCEPT ![node] = "follower"]
    /\ log' = [log EXCEPT ![node] = <<>>]
    /\ UNCHANGED <<term, members, configVersion, configTerm, committed>>

Recover(node) ==
    /\ node \notin up
    /\ up' = up \cup {node}
    /\ role' = [role EXCEPT ![node] = "follower"]
    /\ UNCHANGED <<faultsUsed, term, log, members, configVersion, configTerm,
                   committed>>

Next ==
    \/ \E c \in Node, Q \in SUBSET Node : Elect(c, Q)
    \/ \E c \in Node, v \in Value : AppendEntry(c, v)
    \/ \E a, b \in Node : Replicate(a, b)
    \/ \E a, b \in Node : Rollback(a, b)
    \/ \E c \in Node, Q \in SUBSET Node : Commit(c, Q)
    \/ \E c \in Node, new \in SUBSET Node : Reconfigure(c, new)
    \/ \E a, b \in Node : InstallConfig(a, b)
    \/ \E a, b \in Node : ObserveTerm(a, b)
    \/ \E n \in Node : Crash(n)
    \/ \E n \in Node : Recover(n)

CommitSome(n) == \E Q \in SUBSET Node : Commit(n, Q)

RequiredFairness ==
    /\ \A a, b \in Node :
         /\ WF_vars(Replicate(a, b))
         /\ WF_vars(Rollback(a, b))
         /\ WF_vars(InstallConfig(a, b))
         /\ WF_vars(ObserveTerm(a, b))
    /\ \A n \in Node : WF_vars(CommitSome(n))

Spec == Init /\ [][Next]_vars /\ RequiredFairness

TypeOK ==
    /\ up \subseteq Node
    /\ faultsUsed \in 0..MaxFaults
    /\ term \in [Node -> 0..MaxTerm]
    /\ role \in [Node -> {"follower", "leader"}]
    /\ log \in [Node -> Seq(EntryType)]
    /\ \A n \in Node : Len(log[n]) <= MaxLog
    /\ members \in [Node -> SUBSET Node]
    /\ \A n \in Node : members[n] # {}
    /\ configVersion \in [Node -> 1..MaxConfig]
    /\ configTerm \in [Node -> 0..MaxTerm]
    /\ committed \subseteq CommitType

OneRunningLeaderPerTerm ==
    \A a, b \in up :
      role[a] = "leader" /\ role[b] = "leader" /\ term[a] = term[b] => a = b

StateMachineSafety ==
    \A a, b \in committed : a.index = b.index => a = b

LeaderCompleteness ==
    \A n \in up :
      role[n] = "leader" =>
        \A c \in committed : c.term <= term[n] => Contains(n, c)

Safety == TypeOK /\ OneRunningLeaderPerTerm /\ StateMachineSafety /\ LeaderCompleteness

CommitReady(n) == ENABLED CommitSome(n)
CommittedLast(n) ==
    Len(log[n]) > 0
    /\ [index |-> Len(log[n]),
        term |-> log[n][Len(log[n])].term,
        value |-> log[n][Len(log[n])].value] \in committed

Liveness == \A n \in Node : CommitReady(n) ~> (~CommitReady(n) \/ CommittedLast(n))

=============================================================================
