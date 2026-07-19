------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Client, Replica, Value, Bottom, Writer, MaxSeq

Phase == {"idle", "query", "propagate"}
Operation == {"none", "read", "write"}
Timestamp == 0..MaxSeq
MaybeValue == Value \cup {Bottom}
ReplicaTimestampMap == [Replica -> Timestamp]
ReplicaValueMap == [Replica -> MaybeValue]

VARIABLES phase, operation, pendingValue, responses,
          responseSeq, responseValue, propSeq, propValue, writeAcks,
          replicaSeq, replicaValue, up, result, done, startSeq,
          lastCompletedSeq, lastCompletedValue

Vars == <<phase, operation, pendingValue, responses,
          responseSeq, responseValue, propSeq, propValue, writeAcks,
          replicaSeq, replicaValue, up, result, done, startSeq,
          lastCompletedSeq, lastCompletedValue>>

IsQuorum(Q) ==
    /\ Q \subseteq Replica
    /\ 2 * Cardinality(Q) > Cardinality(Replica)

ResponseTimestamps(c) == {responseSeq[c][r] : r \in responses[c]}

MaxOf(S) == CHOOSE x \in S : \A y \in S : x >= y

MaxResponse(c) == MaxOf(ResponseTimestamps(c))

MaxValues(c) ==
    {responseValue[c][r] :
       r \in {s \in responses[c] : responseSeq[c][s] = MaxResponse(c)}}

Init ==
    /\ phase = [c \in Client |-> "idle"]
    /\ operation = [c \in Client |-> "none"]
    /\ pendingValue = [c \in Client |-> Bottom]
    /\ responses = [c \in Client |-> {}]
    /\ responseSeq = [c \in Client |-> [r \in Replica |-> 0]]
    /\ responseValue = [c \in Client |-> [r \in Replica |-> Bottom]]
    /\ propSeq = [c \in Client |-> 0]
    /\ propValue = [c \in Client |-> Bottom]
    /\ writeAcks = [c \in Client |-> {}]
    /\ replicaSeq = [r \in Replica |-> 0]
    /\ replicaValue = [r \in Replica |-> Bottom]
    /\ up = Replica
    /\ result = [c \in Client |-> Bottom]
    /\ done = [c \in Client |-> FALSE]
    /\ startSeq = [c \in Client |-> 0]
    /\ lastCompletedSeq = 0
    /\ lastCompletedValue = Bottom

BeginWrite(v) ==
    /\ phase[Writer] = "idle"
    /\ ~done[Writer]
    /\ operation[Writer] = "none"
    /\ v \in Value
    /\ phase' = [phase EXCEPT ![Writer] = "query"]
    /\ operation' = [operation EXCEPT ![Writer] = "write"]
    /\ pendingValue' = [pendingValue EXCEPT ![Writer] = v]
    /\ responses' = [responses EXCEPT ![Writer] = {}]
    /\ writeAcks' = [writeAcks EXCEPT ![Writer] = {}]
    /\ result' = [result EXCEPT ![Writer] = Bottom]
    /\ startSeq' = [startSeq EXCEPT ![Writer] = lastCompletedSeq]
    /\ UNCHANGED <<responseSeq, responseValue, propSeq, propValue,
                   replicaSeq, replicaValue, up, done,
                   lastCompletedSeq, lastCompletedValue>>

BeginRead(c) ==
    /\ c \in Client
    /\ phase[c] = "idle"
    /\ ~done[c]
    /\ operation[c] = "none"
    /\ phase' = [phase EXCEPT ![c] = "query"]
    /\ operation' = [operation EXCEPT ![c] = "read"]
    /\ pendingValue' = [pendingValue EXCEPT ![c] = Bottom]
    /\ responses' = [responses EXCEPT ![c] = {}]
    /\ writeAcks' = [writeAcks EXCEPT ![c] = {}]
    /\ result' = [result EXCEPT ![c] = Bottom]
    /\ startSeq' = [startSeq EXCEPT ![c] = lastCompletedSeq]
    /\ UNCHANGED <<responseSeq, responseValue, propSeq, propValue,
                   replicaSeq, replicaValue, up, done,
                   lastCompletedSeq, lastCompletedValue>>

QueryAck(c, r) ==
    /\ c \in Client
    /\ r \in Replica
    /\ phase[c] = "query"
    /\ r \in up
    /\ r \notin responses[c]
    /\ responses' = [responses EXCEPT ![c] = @ \cup {r}]
    /\ responseSeq' = [responseSeq EXCEPT ![c][r] = replicaSeq[r]]
    /\ responseValue' = [responseValue EXCEPT ![c][r] = replicaValue[r]]
    /\ UNCHANGED <<phase, operation, pendingValue, propSeq, propValue,
                   writeAcks, replicaSeq, replicaValue, up, result, done,
                   startSeq, lastCompletedSeq, lastCompletedValue>>

Select(c) ==
    /\ c \in Client
    /\ phase[c] = "query"
    /\ IsQuorum(responses[c])
    /\ IF operation[c] = "write"
          THEN /\ MaxResponse(c) < MaxSeq
               /\ propSeq' = [propSeq EXCEPT ![c] = MaxResponse(c) + 1]
               /\ propValue' = [propValue EXCEPT ![c] = pendingValue[c]]
          ELSE /\ operation[c] = "read"
               /\ propSeq' = [propSeq EXCEPT ![c] = MaxResponse(c)]
               /\ propValue' =
                    [propValue EXCEPT ![c] =
                       IF MaxResponse(c) = 0
                       THEN Bottom
                       ELSE CHOOSE v \in MaxValues(c) : v # Bottom]
    /\ phase' = [phase EXCEPT ![c] = "propagate"]
    /\ writeAcks' = [writeAcks EXCEPT ![c] = {}]
    /\ UNCHANGED <<operation, pendingValue, responses,
                   responseSeq, responseValue, replicaSeq, replicaValue,
                   up, result, done, startSeq,
                   lastCompletedSeq, lastCompletedValue>>

PropagateAck(c, r) ==
    /\ c \in Client
    /\ r \in Replica
    /\ phase[c] = "propagate"
    /\ r \in up
    /\ r \notin writeAcks[c]
    /\ propSeq[c] = replicaSeq[r] => propValue[c] = replicaValue[r]
    /\ replicaSeq' =
         IF propSeq[c] > replicaSeq[r]
         THEN [replicaSeq EXCEPT ![r] = propSeq[c]]
         ELSE replicaSeq
    /\ replicaValue' =
         IF propSeq[c] > replicaSeq[r]
         THEN [replicaValue EXCEPT ![r] = propValue[c]]
         ELSE replicaValue
    /\ writeAcks' = [writeAcks EXCEPT ![c] = @ \cup {r}]
    /\ UNCHANGED <<phase, operation, pendingValue, responses,
                   responseSeq, responseValue, propSeq, propValue,
                   up, result, done, startSeq,
                   lastCompletedSeq, lastCompletedValue>>

Finish(c) ==
    /\ c \in Client
    /\ phase[c] = "propagate"
    /\ IsQuorum(writeAcks[c])
    /\ phase' = [phase EXCEPT ![c] = "idle"]
    /\ done' = [done EXCEPT ![c] = TRUE]
    /\ IF operation[c] = "read"
          THEN /\ result' = [result EXCEPT ![c] = propValue[c]]
               /\ UNCHANGED <<lastCompletedSeq, lastCompletedValue>>
          ELSE /\ operation[c] = "write"
               /\ result' = result
               /\ lastCompletedSeq' = propSeq[c]
               /\ lastCompletedValue' = propValue[c]
    /\ UNCHANGED <<operation, pendingValue, responses,
                   responseSeq, responseValue, propSeq, propValue,
                   writeAcks, replicaSeq, replicaValue, up, startSeq>>

Crash(r) ==
    /\ r \in Replica
    /\ r \in up
    /\ up' = up \ {r}
    /\ UNCHANGED <<phase, operation, pendingValue, responses,
                   responseSeq, responseValue, propSeq, propValue,
                   writeAcks, replicaSeq, replicaValue, result, done,
                   startSeq, lastCompletedSeq, lastCompletedValue>>

Recover(r) ==
    /\ r \in Replica
    /\ r \notin up
    /\ up' = up \cup {r}
    /\ UNCHANGED <<phase, operation, pendingValue, responses,
                   responseSeq, responseValue, propSeq, propValue,
                   writeAcks, replicaSeq, replicaValue, result, done,
                   startSeq, lastCompletedSeq, lastCompletedValue>>

Next ==
    \/ \E v \in Value : BeginWrite(v)
    \/ \E c \in Client : BeginRead(c)
    \/ \E c \in Client, r \in Replica : QueryAck(c, r)
    \/ \E c \in Client : Select(c)
    \/ \E c \in Client, r \in Replica : PropagateAck(c, r)
    \/ \E c \in Client : Finish(c)
    \/ \E r \in Replica : Crash(r)
    \/ \E r \in Replica : Recover(r)

TypeOK ==
    /\ Client # {}
    /\ Replica # {}
    /\ Value # {}
    /\ Writer \in Client
    /\ Bottom \notin Client \cup Replica \cup Value
    /\ MaxSeq \in Nat \ {0}
    /\ phase \in [Client -> Phase]
    /\ operation \in [Client -> Operation]
    /\ pendingValue \in [Client -> MaybeValue]
    /\ responses \in [Client -> SUBSET Replica]
    /\ responseSeq \in [Client -> ReplicaTimestampMap]
    /\ responseValue \in [Client -> ReplicaValueMap]
    /\ propSeq \in [Client -> Timestamp]
    /\ propValue \in [Client -> MaybeValue]
    /\ writeAcks \in [Client -> SUBSET Replica]
    /\ replicaSeq \in ReplicaTimestampMap
    /\ replicaValue \in ReplicaValueMap
    /\ up \in SUBSET Replica
    /\ result \in [Client -> MaybeValue]
    /\ done \in [Client -> BOOLEAN]
    /\ startSeq \in [Client -> Timestamp]
    /\ lastCompletedSeq \in Timestamp
    /\ lastCompletedValue \in MaybeValue

PairConsistency ==
    /\ \A r \in Replica : (replicaSeq[r] = 0) = (replicaValue[r] = Bottom)
    /\ \A r, s \in Replica :
         /\ replicaSeq[r] = replicaSeq[s]
         /\ replicaSeq[r] # 0
         => replicaValue[r] = replicaValue[s]
    /\ (lastCompletedSeq = 0) = (lastCompletedValue = Bottom)

CompletionSafety ==
    /\ \A c \in Client :
         done[c] =>
           /\ phase[c] = "idle"
           /\ operation[c] # "none"
           /\ IsQuorum(writeAcks[c])
           /\ operation[c] = "read" =>
                /\ result[c] = propValue[c]
                /\ propSeq[c] >= startSeq[c]
    /\ lastCompletedSeq # 0 =>
         \E Q \in SUBSET Replica :
           /\ IsQuorum(Q)
           /\ \A r \in Q :
                /\ replicaSeq[r] >= lastCompletedSeq
                /\ replicaSeq[r] = lastCompletedSeq =>
                     replicaValue[r] = lastCompletedValue

Safety == TypeOK /\ PairConsistency /\ CompletionSafety

Fairness ==
    /\ \A c \in Client, r \in Replica : WF_Vars(QueryAck(c, r))
    /\ \A c \in Client : WF_Vars(Select(c))
    /\ \A c \in Client, r \in Replica : WF_Vars(PropagateAck(c, r))
    /\ \A c \in Client : WF_Vars(Finish(c))

Spec == Init /\ [][Next]_Vars /\ Fairness

Liveness ==
    \A c \in Client, Q \in SUBSET Replica :
      [](/\ phase[c] # "idle"
         /\ <>[](/\ IsQuorum(Q) /\ Q \subseteq up)
         => <>done[c])

StateConstraint ==
    /\ Cardinality(Client) = 2
    /\ Cardinality(Replica) = 3

=============================================================================
