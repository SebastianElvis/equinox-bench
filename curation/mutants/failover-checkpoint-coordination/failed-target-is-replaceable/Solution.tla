----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Node, MaxLease, MaxFaults, Majority, None

VARIABLES up, reachable, leader, log, replicas, executed,
          currentLease, leaseTarget, canCheckpoint, takingCheckpoint,
          timedOut, votePayload, checkpoint, faultsUsed

vars == <<up, reachable, leader, log, replicas, executed,
          currentLease, leaseTarget, canCheckpoint, takingCheckpoint,
          timedOut, votePayload, checkpoint, faultsUsed>>

Prefix(s, t) == Len(s) <= Len(t) /\ s = SubSeq(t, 1, Len(s))
Connected == {n \in Node : up[n] /\ reachable[n]}
HasQuorum == Cardinality(Connected) >= Majority

Init ==
    /\ up = [n \in Node |-> TRUE]
    /\ reachable = [n \in Node |-> TRUE]
    /\ leader = None
    /\ log = <<>>
    /\ replicas = [n \in Node |-> <<>>]
    /\ executed = [n \in Node |-> 0]
    /\ currentLease = [n \in Node |-> 0]
    /\ leaseTarget = [n \in Node |-> None]
    /\ canCheckpoint = [n \in Node |-> FALSE]
    /\ takingCheckpoint = [n \in Node |-> FALSE]
    /\ timedOut = {}
    /\ votePayload = [n \in Node |-> 0]
    /\ checkpoint = 0
    /\ faultsUsed = 0

Fail(n) ==
    /\ n \in Node /\ up[n] /\ faultsUsed < MaxFaults
    /\ up' = [up EXCEPT ![n] = FALSE]
    /\ leader' = IF leader = n THEN None ELSE leader
    /\ executed' = [executed EXCEPT ![n] = 0]
    /\ currentLease' = [currentLease EXCEPT ![n] = 0]
    /\ leaseTarget' = [leaseTarget EXCEPT ![n] = None]
    /\ canCheckpoint' = [canCheckpoint EXCEPT ![n] = FALSE]
    /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![n] = FALSE]
    /\ faultsUsed' = faultsUsed + 1
    /\ UNCHANGED <<reachable, log, replicas, timedOut, votePayload, checkpoint>>

Recover(n) ==
    /\ n \in Node /\ ~up[n]
    /\ up' = [up EXCEPT ![n] = TRUE]
    /\ replicas' = [replicas EXCEPT ![n] = log]
    /\ executed' = [executed EXCEPT ![n] = checkpoint]
    /\ currentLease' = [currentLease EXCEPT ![n] = 0]
    /\ leaseTarget' = [leaseTarget EXCEPT ![n] = None]
    /\ canCheckpoint' = [canCheckpoint EXCEPT ![n] = FALSE]
    /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![n] = FALSE]
    /\ UNCHANGED <<reachable, leader, log, timedOut,
                    votePayload, checkpoint, faultsUsed>>

BreakLink(n) ==
    /\ n \in Node /\ reachable[n] /\ faultsUsed < MaxFaults
    /\ reachable' = [reachable EXCEPT ![n] = FALSE]
    /\ faultsUsed' = faultsUsed + 1
    /\ UNCHANGED <<up, leader, log, replicas, executed, currentLease,
                    leaseTarget, canCheckpoint, takingCheckpoint,
                    timedOut, votePayload, checkpoint>>

RestoreLink(n) ==
    /\ n \in Node /\ ~reachable[n]
    /\ reachable' = [reachable EXCEPT ![n] = TRUE]
    /\ UNCHANGED <<up, leader, log, replicas, executed, currentLease,
                    leaseTarget, canCheckpoint, takingCheckpoint,
                    timedOut, votePayload, checkpoint, faultsUsed>>

Elect(n) ==
    /\ n \in Node /\ leader = None /\ up[n] /\ reachable[n]
    /\ HasQuorum
    /\ replicas[n] = log /\ executed[n] = Len(log)
    /\ ~takingCheckpoint[n]
    /\ leader' = n
    /\ canCheckpoint' = [canCheckpoint EXCEPT ![n] = FALSE]
    /\ UNCHANGED <<up, reachable, log, replicas, executed, currentLease,
                    leaseTarget, takingCheckpoint, timedOut, votePayload,
                    checkpoint, faultsUsed>>

Replaceable(l) ==
    \/ currentLease[l] = 0
    \/ currentLease[l] \in timedOut
    \/ /\ leaseTarget[l] \in Node /\ ~up[leaseTarget[l]]
    \/ /\ leaseTarget[l] \in Node
       /\ up[leaseTarget[l]] /\ reachable[leaseTarget[l]]
       /\ votePayload[leaseTarget[l]] > currentLease[l]

IssueLease(target) ==
    /\ target \in Node
    /\ leader \in Node /\ up[leader] /\ reachable[leader] /\ HasQuorum
    /\ target # leader /\ up[target] /\ reachable[target]
    /\ Len(log) < MaxLease
    /\ Replaceable(leader)
    /\ LET k == Len(log) + 1
           recipients == Connected
       IN /\ log' = Append(log, target)
          /\ replicas' =
                [n \in Node |->
                    IF n \in recipients /\ replicas[n] = log
                       THEN Append(replicas[n], target)
                       ELSE replicas[n]]
          /\ currentLease' = [currentLease EXCEPT ![leader] = k]
          /\ leaseTarget' = [leaseTarget EXCEPT ![leader] = target]
    /\ UNCHANGED <<up, reachable, leader, executed, canCheckpoint,
                    takingCheckpoint, timedOut, votePayload, checkpoint,
                    faultsUsed>>

Propagate(src, dst) ==
    /\ src \in Node /\ dst \in Node /\ src # dst
    /\ up[src] /\ up[dst] /\ reachable[src] /\ reachable[dst]
    /\ Len(replicas[dst]) < Len(replicas[src])
    /\ replicas' =
          [replicas EXCEPT ![dst] =
              Append(@, replicas[src][Len(@) + 1])]
    /\ UNCHANGED <<up, reachable, leader, log, executed, currentLease,
                    leaseTarget, canCheckpoint, takingCheckpoint, timedOut,
                    votePayload, checkpoint, faultsUsed>>

Execute(n) ==
    /\ n \in Node /\ up[n] /\ ~takingCheckpoint[n]
    /\ executed[n] < Len(replicas[n])
    /\ LET k == executed[n] + 1
           target == replicas[n][k]
       IN /\ executed' = [executed EXCEPT ![n] = k]
          /\ currentLease' =
                IF n = leader THEN currentLease
                ELSE [currentLease EXCEPT ![n] = k]
          /\ leaseTarget' =
                IF n = leader THEN leaseTarget
                ELSE [leaseTarget EXCEPT ![n] = target]
          /\ canCheckpoint' =
                [canCheckpoint EXCEPT
                    ![n] = (n # leader /\ target = n /\ k \notin timedOut)]
    /\ UNCHANGED <<up, reachable, leader, log, replicas, takingCheckpoint,
                    timedOut, votePayload, checkpoint, faultsUsed>>

StartCheckpoint(n) ==
    /\ n \in Node /\ up[n] /\ canCheckpoint[n]
    /\ ~takingCheckpoint[n] /\ n # leader
    /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![n] = TRUE]
    /\ UNCHANGED <<up, reachable, leader, log, replicas, executed,
                    currentLease, leaseTarget, canCheckpoint, timedOut,
                    votePayload, checkpoint, faultsUsed>>

FinishCheckpoint(n) ==
    /\ n \in Node /\ up[n] /\ takingCheckpoint[n] /\ n # leader
    /\ checkpoint' = IF checkpoint < executed[n] THEN executed[n] ELSE checkpoint
    /\ votePayload' = [votePayload EXCEPT ![n] = executed[n] + 1]
    /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![n] = FALSE]
    /\ canCheckpoint' = [canCheckpoint EXCEPT ![n] = FALSE]
    /\ currentLease' = [currentLease EXCEPT ![n] = 0]
    /\ leaseTarget' = [leaseTarget EXCEPT ![n] = None]
    /\ UNCHANGED <<up, reachable, leader, log, replicas, executed,
                    timedOut, faultsUsed>>

ExpireLease(k) ==
    /\ k \in 1..Len(log) /\ k \notin timedOut
    /\ timedOut' = timedOut \cup {k}
    /\ canCheckpoint' =
          [n \in Node |->
              IF currentLease[n] = k THEN FALSE ELSE canCheckpoint[n]]
    /\ takingCheckpoint' =
          [n \in Node |->
              IF currentLease[n] = k THEN FALSE ELSE takingCheckpoint[n]]
    /\ UNCHANGED <<up, reachable, leader, log, replicas, executed,
                    currentLease, leaseTarget, votePayload, checkpoint,
                    faultsUsed>>

Next ==
    \/ \E n \in Node : Fail(n) \/ Recover(n) \/ BreakLink(n) \/ RestoreLink(n)
    \/ \E n \in Node : Elect(n) \/ Execute(n) \/
                       StartCheckpoint(n) \/ FinishCheckpoint(n)
    \/ \E t \in Node : IssueLease(t)
    \/ \E s, d \in Node : Propagate(s, d)
    \/ \E k \in 1..MaxLease : ExpireLease(k)

TypeOK ==
    /\ up \in [Node -> BOOLEAN]
    /\ reachable \in [Node -> BOOLEAN]
    /\ leader \in Node \cup {None}
    /\ log \in Seq(Node) /\ Len(log) <= MaxLease
    /\ replicas \in [Node -> Seq(Node)]
    /\ executed \in [Node -> 0..MaxLease]
    /\ currentLease \in [Node -> 0..MaxLease]
    /\ leaseTarget \in [Node -> Node \cup {None}]
    /\ canCheckpoint \in [Node -> BOOLEAN]
    /\ takingCheckpoint \in [Node -> BOOLEAN]
    /\ timedOut \subseteq 1..MaxLease
    /\ votePayload \in [Node -> 0..(MaxLease + 1)]
    /\ checkpoint \in 0..MaxLease
    /\ faultsUsed \in 0..MaxFaults

Safety ==
    /\ TypeOK
    /\ \A n \in Node : Prefix(replicas[n], log)
    /\ \A n \in Node : executed[n] <= Len(replicas[n])
    /\ Cardinality({n \in Node : canCheckpoint[n] \/ takingCheckpoint[n]}) <= 1
    /\ leader \in Node => ~canCheckpoint[leader] /\ ~takingCheckpoint[leader]
    /\ \A n \in Node :
          canCheckpoint[n] =>
            /\ currentLease[n] \in 1..Len(log)
            /\ leaseTarget[n] = n
            /\ currentLease[n] \notin timedOut
    /\ \A n \in Node : takingCheckpoint[n] => canCheckpoint[n]

HExecute(n) == Execute(n)
HStart(n) == StartCheckpoint(n)
HFinish(n) == FinishCheckpoint(n)
HPropagate(n) == \E s \in Node : Propagate(s, n)
HElect == \E n \in Node : Elect(n)

Spec ==
    /\ Init /\ [][Next]_vars
    /\ \A n \in Node :
          /\ WF_vars(Recover(n)) /\ WF_vars(RestoreLink(n))
          /\ WF_vars(HExecute(n)) /\ WF_vars(HPropagate(n))
          /\ WF_vars(HStart(n)) /\ WF_vars(HFinish(n))
    /\ WF_vars(HElect)

Liveness ==
    /\ \A n \in Node : [](takingCheckpoint[n] => <>~takingCheckpoint[n])
    /\ \A n \in Node : [](canCheckpoint[n] => <>(takingCheckpoint[n] \/ ~canCheckpoint[n]))

=============================================================================
