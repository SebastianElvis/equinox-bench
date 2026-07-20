------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Client, Replica, Value, Bottom, Writer, MaxSeq

Phase == {"idle", "query", "propagate"}
Operation == {"none", "read", "write"}
Timestamp == 0..MaxSeq
MaybeValue == Value \cup {Bottom}
ReplicaTimestampMap == [Replica -> Timestamp]
ReplicaValueMap == [Replica -> MaybeValue]

(* --algorithm ABDReadRepair {
variables
  phase = [c \in Client |-> "idle"],
  operation = [c \in Client |-> "none"],
  pendingValue = [c \in Client |-> Bottom],
  responses = [c \in Client |-> {}],
  responseSeq = [c \in Client |-> [r \in Replica |-> 0]],
  responseValue = [c \in Client |-> [r \in Replica |-> Bottom]],
  propSeq = [c \in Client |-> 0],
  propValue = [c \in Client |-> Bottom],
  writeAcks = [c \in Client |-> {}],
  replicaSeq = [r \in Replica |-> 0],
  replicaValue = [r \in Replica |-> Bottom],
  up = Replica,
  result = [c \in Client |-> Bottom],
  done = [c \in Client |-> FALSE],
  startSeq = [c \in Client |-> 0],
  lastCompletedSeq = 0,
  lastCompletedValue = Bottom;

define {
  IsQuorum(Q) ==
      /\ Q \subseteq Replica
      /\ 2 * Cardinality(Q) > Cardinality(Replica)

  ResponseTimestamps(c) == {responseSeq[c][r] : r \in responses[c]}

  MaxOf(S) == CHOOSE x \in S : \A y \in S : x >= y

  MaxResponse(c) == MaxOf(ResponseTimestamps(c))

  MaxValues(c) ==
      {responseValue[c][r] :
         r \in {s \in responses[c] : responseSeq[c][s] = MaxResponse(c)}}
}

process (WriteStarter \in
  {<<"begin-write", v>> : v \in Value}) {
BeginWriteLoop:
  while (TRUE) {
    await phase[Writer] = "idle"
          /\ ~done[Writer]
          /\ operation[Writer] = "none";
    phase[Writer] := "query";
    operation[Writer] := "write";
    pendingValue[Writer] := self[2];
    responses[Writer] := {};
    writeAcks[Writer] := {};
    result[Writer] := Bottom;
    startSeq[Writer] := lastCompletedSeq;
  };
}

process (ReadStarter \in
  {<<"begin-read", c>> : c \in Client}) {
BeginReadLoop:
  while (TRUE) {
    await phase[self[2]] = "idle"
          /\ ~done[self[2]]
          /\ operation[self[2]] = "none";
    phase[self[2]] := "query";
    operation[self[2]] := "read";
    pendingValue[self[2]] := Bottom;
    responses[self[2]] := {};
    writeAcks[self[2]] := {};
    result[self[2]] := Bottom;
    startSeq[self[2]] := lastCompletedSeq;
  };
}

fair process (QueryResponder \in
  {<<"query-ack", c, r>> : c \in Client, r \in Replica}) {
QueryAckLoop:
  while (TRUE) {
    await phase[self[2]] = "query"
          /\ self[3] \in up
          /\ self[3] \notin responses[self[2]];
    responses[self[2]] := responses[self[2]] \cup {self[3]};
    responseSeq[self[2]][self[3]] := replicaSeq[self[3]];
    responseValue[self[2]][self[3]] := replicaValue[self[3]];
  };
}

fair process (Selector \in
  {<<"select", c>> : c \in Client}) {
SelectLoop:
  while (TRUE) {
    await phase[self[2]] = "query"
          /\ IsQuorum(responses[self[2]]);
    with (m = MaxResponse(self[2])) {
      if (operation[self[2]] = "write") {
        await m < MaxSeq;
        propSeq[self[2]] := m + 1;
        propValue[self[2]] := pendingValue[self[2]];
      } else {
        await operation[self[2]] = "read";
        propSeq[self[2]] := m;
        if (m = 0) {
          propValue[self[2]] := Bottom;
        } else {
          with (v \in {x \in MaxValues(self[2]) : x # Bottom}) {
            propValue[self[2]] := v;
          };
        };
      };
    };
    phase[self[2]] := "propagate";
    writeAcks[self[2]] := {};
  };
}

fair process (PropagationResponder \in
  {<<"propagate-ack", c, r>> : c \in Client, r \in Replica}) {
PropagateAckLoop:
  while (TRUE) {
    await phase[self[2]] = "propagate"
          /\ self[3] \in up
          /\ self[3] \notin writeAcks[self[2]]
          /\ (propSeq[self[2]] # replicaSeq[self[3]]
              \/ propValue[self[2]] = replicaValue[self[3]]);
    if (propSeq[self[2]] > replicaSeq[self[3]]) {
      replicaSeq[self[3]] := propSeq[self[2]];
      replicaValue[self[3]] := propValue[self[2]];
    };
    writeAcks[self[2]] := writeAcks[self[2]] \cup {self[3]};
  };
}

fair process (Finisher \in
  {<<"finish", c>> : c \in Client}) {
FinishLoop:
  while (TRUE) {
    await phase[self[2]] = "propagate"
          /\ IsQuorum(writeAcks[self[2]]);
    phase[self[2]] := "idle";
    done[self[2]] := TRUE;
    if (operation[self[2]] = "read") {
      result[self[2]] := propValue[self[2]];
    } else {
      await operation[self[2]] = "write";
      lastCompletedSeq := propSeq[self[2]];
      lastCompletedValue := propValue[self[2]];
    };
  };
}

process (Crasher \in
  {<<"crash", r>> : r \in Replica}) {
CrashLoop:
  while (TRUE) {
    await self[2] \in up;
    up := up \ {self[2]};
  };
}

process (Recoverer \in
  {<<"recover", r>> : r \in Replica}) {
RecoverLoop:
  while (TRUE) {
    await self[2] \notin up;
    up := up \cup {self[2]};
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "9d1b4d74" /\ chksum(tla) = "fb7b0202")
VARIABLES phase, operation, pendingValue, responses, responseSeq, 
          responseValue, propSeq, propValue, writeAcks, replicaSeq, 
          replicaValue, up, result, done, startSeq, lastCompletedSeq, 
          lastCompletedValue

(* define statement *)
IsQuorum(Q) ==
    /\ Q \subseteq Replica
    /\ 2 * Cardinality(Q) > Cardinality(Replica)

ResponseTimestamps(c) == {responseSeq[c][r] : r \in responses[c]}

MaxOf(S) == CHOOSE x \in S : \A y \in S : x >= y

MaxResponse(c) == MaxOf(ResponseTimestamps(c))

MaxValues(c) ==
    {responseValue[c][r] :
       r \in {s \in responses[c] : responseSeq[c][s] = MaxResponse(c)}}


vars == << phase, operation, pendingValue, responses, responseSeq, 
           responseValue, propSeq, propValue, writeAcks, replicaSeq, 
           replicaValue, up, result, done, startSeq, lastCompletedSeq, 
           lastCompletedValue >>

ProcSet == ({<<"begin-write", v>> : v \in Value}) \cup ({<<"begin-read", c>> : c \in Client}) \cup ({<<"query-ack", c, r>> : c \in Client, r \in Replica}) \cup ({<<"select", c>> : c \in Client}) \cup ({<<"propagate-ack", c, r>> : c \in Client, r \in Replica}) \cup ({<<"finish", c>> : c \in Client}) \cup ({<<"crash", r>> : r \in Replica}) \cup ({<<"recover", r>> : r \in Replica})

Init == (* Global variables *)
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

WriteStarter(self) == /\ phase[Writer] = "idle"
                         /\ ~done[Writer]
                         /\ operation[Writer] = "none"
                      /\ phase' = [phase EXCEPT ![Writer] = "query"]
                      /\ operation' = [operation EXCEPT ![Writer] = "write"]
                      /\ pendingValue' = [pendingValue EXCEPT ![Writer] = self[2]]
                      /\ responses' = [responses EXCEPT ![Writer] = {}]
                      /\ writeAcks' = [writeAcks EXCEPT ![Writer] = {}]
                      /\ result' = [result EXCEPT ![Writer] = Bottom]
                      /\ startSeq' = [startSeq EXCEPT ![Writer] = lastCompletedSeq]
                      /\ UNCHANGED << responseSeq, responseValue, propSeq, 
                                      propValue, replicaSeq, replicaValue, up, 
                                      done, lastCompletedSeq, 
                                      lastCompletedValue >>

ReadStarter(self) == /\ phase[self[2]] = "idle"
                        /\ ~done[self[2]]
                        /\ operation[self[2]] = "none"
                     /\ phase' = [phase EXCEPT ![self[2]] = "query"]
                     /\ operation' = [operation EXCEPT ![self[2]] = "read"]
                     /\ pendingValue' = [pendingValue EXCEPT ![self[2]] = Bottom]
                     /\ responses' = [responses EXCEPT ![self[2]] = {}]
                     /\ writeAcks' = [writeAcks EXCEPT ![self[2]] = {}]
                     /\ result' = [result EXCEPT ![self[2]] = Bottom]
                     /\ startSeq' = [startSeq EXCEPT ![self[2]] = lastCompletedSeq]
                     /\ UNCHANGED << responseSeq, responseValue, propSeq, 
                                     propValue, replicaSeq, replicaValue, up, 
                                     done, lastCompletedSeq, 
                                     lastCompletedValue >>

QueryResponder(self) == /\ phase[self[2]] = "query"
                           /\ self[3] \in up
                           /\ self[3] \notin responses[self[2]]
                        /\ responses' = [responses EXCEPT ![self[2]] = responses[self[2]] \cup {self[3]}]
                        /\ responseSeq' = [responseSeq EXCEPT ![self[2]][self[3]] = replicaSeq[self[3]]]
                        /\ responseValue' = [responseValue EXCEPT ![self[2]][self[3]] = replicaValue[self[3]]]
                        /\ UNCHANGED << phase, operation, pendingValue, 
                                        propSeq, propValue, writeAcks, 
                                        replicaSeq, replicaValue, up, result, 
                                        done, startSeq, lastCompletedSeq, 
                                        lastCompletedValue >>

Selector(self) == /\ phase[self[2]] = "query"
                     /\ IsQuorum(responses[self[2]])
                  /\ LET m == MaxResponse(self[2]) IN
                       IF operation[self[2]] = "write"
                          THEN /\ m < MaxSeq
                               /\ propSeq' = [propSeq EXCEPT ![self[2]] = m + 1]
                               /\ propValue' = [propValue EXCEPT ![self[2]] = pendingValue[self[2]]]
                          ELSE /\ operation[self[2]] = "read"
                               /\ propSeq' = [propSeq EXCEPT ![self[2]] = m]
                               /\ IF m = 0
                                     THEN /\ propValue' = [propValue EXCEPT ![self[2]] = Bottom]
                                     ELSE /\ \E v \in {x \in MaxValues(self[2]) : x # Bottom}:
                                               propValue' = [propValue EXCEPT ![self[2]] = v]
                  /\ phase' = [phase EXCEPT ![self[2]] = "propagate"]
                  /\ writeAcks' = [writeAcks EXCEPT ![self[2]] = {}]
                  /\ UNCHANGED << operation, pendingValue, responses, 
                                  responseSeq, responseValue, replicaSeq, 
                                  replicaValue, up, result, done, startSeq, 
                                  lastCompletedSeq, lastCompletedValue >>

PropagationResponder(self) == /\ phase[self[2]] = "propagate"
                                 /\ self[3] \in up
                                 /\ self[3] \notin writeAcks[self[2]]
                                 /\ (propSeq[self[2]] # replicaSeq[self[3]]
                                     \/ propValue[self[2]] = replicaValue[self[3]])
                              /\ IF propSeq[self[2]] > replicaSeq[self[3]]
                                    THEN /\ replicaSeq' = [replicaSeq EXCEPT ![self[3]] = propSeq[self[2]]]
                                         /\ replicaValue' = [replicaValue EXCEPT ![self[3]] = propValue[self[2]]]
                                    ELSE /\ TRUE
                                         /\ UNCHANGED << replicaSeq, 
                                                         replicaValue >>
                              /\ writeAcks' = [writeAcks EXCEPT ![self[2]] = writeAcks[self[2]] \cup {self[3]}]
                              /\ UNCHANGED << phase, operation, pendingValue, 
                                              responses, responseSeq, 
                                              responseValue, propSeq, 
                                              propValue, up, result, done, 
                                              startSeq, lastCompletedSeq, 
                                              lastCompletedValue >>

Finisher(self) == /\ phase[self[2]] = "propagate"
                     /\ IsQuorum(writeAcks[self[2]])
                  /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                  /\ done' = [done EXCEPT ![self[2]] = TRUE]
                  /\ IF operation[self[2]] = "read"
                        THEN /\ result' = [result EXCEPT ![self[2]] = propValue[self[2]]]
                             /\ UNCHANGED << lastCompletedSeq, 
                                             lastCompletedValue >>
                        ELSE /\ operation[self[2]] = "write"
                             /\ lastCompletedSeq' = propSeq[self[2]]
                             /\ lastCompletedValue' = propValue[self[2]]
                             /\ UNCHANGED result
                  /\ UNCHANGED << operation, pendingValue, responses, 
                                  responseSeq, responseValue, propSeq, 
                                  propValue, writeAcks, replicaSeq, 
                                  replicaValue, up, startSeq >>

Crasher(self) == /\ self[2] \in up
                 /\ up' = up \ {self[2]}
                 /\ UNCHANGED << phase, operation, pendingValue, responses, 
                                 responseSeq, responseValue, propSeq, 
                                 propValue, writeAcks, replicaSeq, 
                                 replicaValue, result, done, startSeq, 
                                 lastCompletedSeq, lastCompletedValue >>

Recoverer(self) == /\ self[2] \notin up
                   /\ up' = (up \cup {self[2]})
                   /\ UNCHANGED << phase, operation, pendingValue, responses, 
                                   responseSeq, responseValue, propSeq, 
                                   propValue, writeAcks, replicaSeq, 
                                   replicaValue, result, done, startSeq, 
                                   lastCompletedSeq, lastCompletedValue >>

Next == (\E self \in {<<"begin-write", v>> : v \in Value}: WriteStarter(self))
           \/ (\E self \in {<<"begin-read", c>> : c \in Client}: ReadStarter(self))
           \/ (\E self \in {<<"query-ack", c, r>> : c \in Client, r \in Replica}: QueryResponder(self))
           \/ (\E self \in {<<"select", c>> : c \in Client}: Selector(self))
           \/ (\E self \in {<<"propagate-ack", c, r>> : c \in Client, r \in Replica}: PropagationResponder(self))
           \/ (\E self \in {<<"finish", c>> : c \in Client}: Finisher(self))
           \/ (\E self \in {<<"crash", r>> : r \in Replica}: Crasher(self))
           \/ (\E self \in {<<"recover", r>> : r \in Replica}: Recoverer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"query-ack", c, r>> : c \in Client, r \in Replica} : WF_vars(QueryResponder(self))
        /\ \A self \in {<<"select", c>> : c \in Client} : WF_vars(Selector(self))
        /\ \A self \in {<<"propagate-ack", c, r>> : c \in Client, r \in Replica} : WF_vars(PropagationResponder(self))
        /\ \A self \in {<<"finish", c>> : c \in Client} : WF_vars(Finisher(self))

\* END TRANSLATION 

\* The PlusCal translator inserts Init, Next, Spec, vars, and the process
\* actions above. These wrappers preserve the benchmark's exact public API.
Vars == vars

BeginWrite(v) ==
    v \in Value /\ WriteStarter(<<"begin-write", v>>)

BeginRead(c) ==
    c \in Client /\ ReadStarter(<<"begin-read", c>>)

QueryAck(c, r) ==
    c \in Client /\ r \in Replica /\
    QueryResponder(<<"query-ack", c, r>>)

Select(c) ==
    c \in Client /\ Selector(<<"select", c>>)

PropagateAck(c, r) ==
    c \in Client /\ r \in Replica /\
    PropagationResponder(<<"propagate-ack", c, r>>)

Finish(c) ==
    c \in Client /\ Finisher(<<"finish", c>>)

Crash(r) ==
    r \in Replica /\ Crasher(<<"crash", r>>)

Recover(r) ==
    r \in Replica /\ Recoverer(<<"recover", r>>)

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

Liveness ==
    \A c \in Client, Q \in SUBSET Replica :
      [](/\ phase[c] # "idle"
         /\ <>[](/\ IsQuorum(Q) /\ Q \subseteq up)
         => <>done[c])

StateConstraint ==
    /\ Cardinality(Client) = 2
    /\ Cardinality(Replica) = 3

=============================================================================
