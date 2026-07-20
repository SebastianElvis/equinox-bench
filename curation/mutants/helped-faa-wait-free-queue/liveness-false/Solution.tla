------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Thread, Value, MaxTicket, RetryLimit, MaxActive,
          NoValue, EmptyResult, OkResult, EmptyCell, SkippedCell, NoThread

Pos == 1..MaxTicket
Phase == {"idle", "reserving", "trying", "waiting", "complete"}
OpKind == {"none", "enqueue", "dequeue"}
RequestStage == {"inactive", "announced", "claimed", "reserved",
                 "installed", "done"}
CellDomain == Value \cup {EmptyCell, SkippedCell}
ResultDomain == Value \cup {NoValue, EmptyResult, OkResult}

VARIABLES phase, op, input, output, ticket, retries, enqIndex, deqIndex,
          cellValue, cellTaken, cellEnqReq, cellDeqReq, reqStage, reqTicket,
          reqResult, claimedBy, completed

vars == <<phase, op, input, output, ticket, retries, enqIndex, deqIndex,
          cellValue, cellTaken, cellEnqReq, cellDeqReq, reqStage, reqTicket,
          reqResult, claimedBy, completed>>

DistinctSpecials ==
    /\ NoValue \notin Value
    /\ EmptyResult \notin Value \cup {NoValue}
    /\ OkResult \notin Value \cup {NoValue, EmptyResult}
    /\ EmptyCell \notin Value \cup {NoValue, EmptyResult, OkResult}
    /\ SkippedCell \notin
         Value \cup {NoValue, EmptyResult, OkResult, EmptyCell}
    /\ NoThread \notin Thread

Assumptions ==
    /\ Cardinality(Thread) >= 2
    /\ Value # {}
    /\ MaxTicket \in Nat \ {0}
    /\ RetryLimit \in Nat
    /\ MaxActive \in 1..Cardinality(Thread)
    /\ DistinctSpecials

TypeOK ==
    /\ Assumptions
    /\ phase \in [Thread -> Phase]
    /\ op \in [Thread -> OpKind]
    /\ input \in [Thread -> Value \cup {NoValue}]
    /\ output \in [Thread -> ResultDomain]
    /\ ticket \in [Thread -> 0..MaxTicket]
    /\ retries \in [Thread -> 0..RetryLimit]
    /\ enqIndex \in 1..(MaxTicket + 1)
    /\ deqIndex \in 1..(MaxTicket + 1)
    /\ cellValue \in [Pos -> CellDomain]
    /\ cellTaken \in [Pos -> BOOLEAN]
    /\ cellEnqReq \in [Pos -> Thread \cup {NoThread}]
    /\ cellDeqReq \in [Pos -> Thread \cup {NoThread}]
    /\ reqStage \in [Thread -> RequestStage]
    /\ reqTicket \in [Thread -> 0..MaxTicket]
    /\ reqResult \in [Thread -> ResultDomain]
    /\ claimedBy \in [Thread -> Thread \cup {NoThread}]
    /\ completed \in Seq(Thread)

Init ==
    /\ phase = [p \in Thread |-> "idle"]
    /\ op = [p \in Thread |-> "none"]
    /\ input = [p \in Thread |-> NoValue]
    /\ output = [p \in Thread |-> NoValue]
    /\ ticket = [p \in Thread |-> 0]
    /\ retries = [p \in Thread |-> 0]
    /\ enqIndex = 1
    /\ deqIndex = 1
    /\ cellValue = [i \in Pos |-> EmptyCell]
    /\ cellTaken = [i \in Pos |-> FALSE]
    /\ cellEnqReq = [i \in Pos |-> NoThread]
    /\ cellDeqReq = [i \in Pos |-> NoThread]
    /\ reqStage = [p \in Thread |-> "inactive"]
    /\ reqTicket = [p \in Thread |-> 0]
    /\ reqResult = [p \in Thread |-> NoValue]
    /\ claimedBy = [p \in Thread |-> NoThread]
    /\ completed = <<>>

EarlierSettled(i) ==
    \A j \in Pos :
      j < i => cellValue[j] = SkippedCell \/ cellTaken[j]

BeginEnqueue(p, v) ==
    /\ p \in Thread
    /\ v \in Value
    /\ phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![p] = "reserving"]
    /\ op' = [op EXCEPT ![p] = "enqueue"]
    /\ input' = [input EXCEPT ![p] = v]
    /\ output' = [output EXCEPT ![p] = NoValue]
    /\ ticket' = [ticket EXCEPT ![p] = 0]
    /\ retries' = [retries EXCEPT ![p] = 0]
    /\ reqStage' = [reqStage EXCEPT ![p] = "inactive"]
    /\ reqTicket' = [reqTicket EXCEPT ![p] = 0]
    /\ reqResult' = [reqResult EXCEPT ![p] = NoValue]
    /\ claimedBy' = [claimedBy EXCEPT ![p] = NoThread]
    /\ UNCHANGED <<enqIndex, deqIndex, cellValue, cellTaken, cellEnqReq,
                   cellDeqReq, completed>>

BeginDequeue(p) ==
    /\ p \in Thread
    /\ phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![p] = "reserving"]
    /\ op' = [op EXCEPT ![p] = "dequeue"]
    /\ input' = [input EXCEPT ![p] = NoValue]
    /\ output' = [output EXCEPT ![p] = NoValue]
    /\ ticket' = [ticket EXCEPT ![p] = 0]
    /\ retries' = [retries EXCEPT ![p] = 0]
    /\ reqStage' = [reqStage EXCEPT ![p] = "inactive"]
    /\ reqTicket' = [reqTicket EXCEPT ![p] = 0]
    /\ reqResult' = [reqResult EXCEPT ![p] = NoValue]
    /\ claimedBy' = [claimedBy EXCEPT ![p] = NoThread]
    /\ UNCHANGED <<enqIndex, deqIndex, cellValue, cellTaken, cellEnqReq,
                   cellDeqReq, completed>>

ReserveEnqueue(p) ==
    /\ p \in Thread
    /\ phase[p] = "reserving"
    /\ op[p] = "enqueue"
    /\ enqIndex <= MaxTicket
    /\ ticket' = [ticket EXCEPT ![p] = enqIndex]
    /\ enqIndex' = enqIndex + 1
    /\ phase' = [phase EXCEPT ![p] = "trying"]
    /\ UNCHANGED <<op, input, output, retries, deqIndex, cellValue, cellTaken,
                   cellEnqReq, cellDeqReq, reqStage, reqTicket, reqResult,
                   claimedBy, completed>>

ReserveDequeue(p) ==
    /\ p \in Thread
    /\ phase[p] = "reserving"
    /\ op[p] = "dequeue"
    /\ deqIndex <= MaxTicket
    /\ ticket' = [ticket EXCEPT ![p] = deqIndex]
    /\ deqIndex' = deqIndex + 1
    /\ phase' = [phase EXCEPT ![p] = "trying"]
    /\ UNCHANGED <<op, input, output, retries, enqIndex, cellValue, cellTaken,
                   cellEnqReq, cellDeqReq, reqStage, reqTicket, reqResult,
                   claimedBy, completed>>

PublishFast(p) ==
    /\ p \in Thread
    /\ phase[p] = "trying"
    /\ op[p] = "enqueue"
    /\ cellValue[ticket[p]] = EmptyCell
    /\ cellValue' = [cellValue EXCEPT ![ticket[p]] = input[p]]
    /\ output' = [output EXCEPT ![p] = OkResult]
    /\ phase' = [phase EXCEPT ![p] = "complete"]
    /\ completed' = Append(completed, p)
    /\ UNCHANGED <<op, input, ticket, retries, enqIndex, deqIndex, cellTaken,
                   cellEnqReq, cellDeqReq, reqStage, reqTicket, reqResult,
                   claimedBy>>

TakeFast(p) ==
    /\ p \in Thread
    /\ phase[p] = "trying"
    /\ op[p] = "dequeue"
    /\ cellValue[ticket[p]] \in Value
    /\ ~cellTaken[ticket[p]]
    /\ EarlierSettled(ticket[p])
    /\ cellTaken' = [cellTaken EXCEPT ![ticket[p]] = TRUE]
    /\ output' = [output EXCEPT ![p] = cellValue[ticket[p]]]
    /\ phase' = [phase EXCEPT ![p] = "complete"]
    /\ completed' = Append(completed, p)
    /\ UNCHANGED <<op, input, ticket, retries, enqIndex, deqIndex, cellValue,
                   cellEnqReq, cellDeqReq, reqStage, reqTicket, reqResult,
                   claimedBy>>

ObserveEmpty(p) ==
    /\ p \in Thread
    /\ phase[p] = "trying"
    /\ op[p] = "dequeue"
    /\ cellValue[ticket[p]] = EmptyCell
    /\ enqIndex <= ticket[p]
    /\ cellValue' = [cellValue EXCEPT ![ticket[p]] = SkippedCell]
    /\ output' = [output EXCEPT ![p] = EmptyResult]
    /\ phase' = [phase EXCEPT ![p] = "complete"]
    /\ completed' = Append(completed, p)
    /\ UNCHANGED <<op, input, ticket, retries, enqIndex, deqIndex, cellTaken,
                   cellEnqReq, cellDeqReq, reqStage, reqTicket, reqResult,
                   claimedBy>>

FastSuccessEnabled(p) ==
    \/ /\ op[p] = "enqueue"
       /\ cellValue[ticket[p]] = EmptyCell
    \/ /\ op[p] = "dequeue"
       /\ cellValue[ticket[p]] \in Value
       /\ ~cellTaken[ticket[p]]
       /\ EarlierSettled(ticket[p])
    \/ /\ op[p] = "dequeue"
       /\ cellValue[ticket[p]] = EmptyCell
       /\ enqIndex <= ticket[p]

FastBlocked(p) ==
    /\ phase[p] = "trying"
    /\ ~FastSuccessEnabled(p)

RetryFast(p) ==
    /\ p \in Thread
    /\ FastBlocked(p)
    /\ retries[p] < RetryLimit
    /\ retries' = [retries EXCEPT ![p] = @ + 1]
    /\ ticket' = [ticket EXCEPT ![p] = 0]
    /\ phase' = [phase EXCEPT ![p] = "reserving"]
    /\ UNCHANGED <<op, input, output, enqIndex, deqIndex, cellValue, cellTaken,
                   cellEnqReq, cellDeqReq, reqStage, reqTicket, reqResult,
                   claimedBy, completed>>

AnnounceSlow(p) ==
    /\ p \in Thread
    /\ FastBlocked(p)
    /\ retries[p] = RetryLimit
    /\ phase' = [phase EXCEPT ![p] = "waiting"]
    /\ reqStage' = [reqStage EXCEPT ![p] = "announced"]
    /\ reqTicket' = [reqTicket EXCEPT ![p] = 0]
    /\ reqResult' = [reqResult EXCEPT ![p] = NoValue]
    /\ claimedBy' = [claimedBy EXCEPT ![p] = NoThread]
    /\ UNCHANGED <<op, input, output, ticket, retries, enqIndex, deqIndex,
                   cellValue, cellTaken, cellEnqReq, cellDeqReq, completed>>

ClaimRequest(h, p) ==
    /\ h \in Thread
    /\ p \in Thread
    /\ reqStage[p] = "announced"
    /\ claimedBy[p] = NoThread
    /\ reqStage' = [reqStage EXCEPT ![p] = "claimed"]
    /\ claimedBy' = [claimedBy EXCEPT ![p] = h]
    /\ UNCHANGED <<phase, op, input, output, ticket, retries, enqIndex,
                   deqIndex, cellValue, cellTaken, cellEnqReq, cellDeqReq,
                   reqTicket, reqResult, completed>>

HelpReserve(h, p) ==
    /\ h \in Thread
    /\ p \in Thread
    /\ claimedBy[p] = h
    /\ reqStage[p] = "claimed"
    /\ IF op[p] = "enqueue"
          THEN /\ enqIndex <= MaxTicket
               /\ reqTicket' = [reqTicket EXCEPT ![p] = enqIndex]
               /\ enqIndex' = enqIndex + 1
               /\ UNCHANGED deqIndex
          ELSE /\ op[p] = "dequeue"
               /\ deqIndex <= MaxTicket
               /\ reqTicket' = [reqTicket EXCEPT ![p] = deqIndex]
               /\ deqIndex' = deqIndex + 1
               /\ UNCHANGED enqIndex
    /\ reqStage' = [reqStage EXCEPT ![p] = "reserved"]
    /\ UNCHANGED <<phase, op, input, output, ticket, retries, cellValue,
                   cellTaken, cellEnqReq, cellDeqReq, reqResult, claimedBy,
                   completed>>

HelpInstall(h, p) ==
    /\ h \in Thread
    /\ p \in Thread
    /\ claimedBy[p] = h
    /\ reqStage[p] = "reserved"
    /\ IF op[p] = "enqueue"
          THEN /\ cellValue[reqTicket[p]] = EmptyCell
               /\ cellEnqReq[reqTicket[p]] \in {NoThread, p}
               /\ cellEnqReq' =
                    [cellEnqReq EXCEPT ![reqTicket[p]] = p]
               /\ UNCHANGED cellDeqReq
          ELSE /\ op[p] = "dequeue"
               /\ cellDeqReq[reqTicket[p]] \in {NoThread, p}
               /\ cellDeqReq' =
                    [cellDeqReq EXCEPT ![reqTicket[p]] = p]
               /\ UNCHANGED cellEnqReq
    /\ reqStage' = [reqStage EXCEPT ![p] = "installed"]
    /\ UNCHANGED <<phase, op, input, output, ticket, retries, enqIndex,
                   deqIndex, cellValue, cellTaken, reqTicket, reqResult,
                   claimedBy, completed>>

SlowCellUnusable(p) ==
    \/ /\ op[p] = "enqueue"
       /\ cellValue[reqTicket[p]] # EmptyCell
    \/ /\ op[p] = "dequeue"
       /\ cellValue[reqTicket[p]] = SkippedCell \/ cellTaken[reqTicket[p]]

HelpRetry(h, p) ==
    /\ h \in Thread
    /\ p \in Thread
    /\ claimedBy[p] = h
    /\ reqStage[p] = "reserved"
    /\ SlowCellUnusable(p)
    /\ reqStage' = [reqStage EXCEPT ![p] = "claimed"]
    /\ reqTicket' = [reqTicket EXCEPT ![p] = 0]
    /\ UNCHANGED <<phase, op, input, output, ticket, retries, enqIndex,
                   deqIndex, cellValue, cellTaken, cellEnqReq, cellDeqReq,
                   reqResult, claimedBy, completed>>

HelpCompleteEnqueue(h, p) ==
    /\ op[p] = "enqueue"
    /\ cellEnqReq[reqTicket[p]] = p
    /\ cellValue[reqTicket[p]] = EmptyCell
    /\ cellValue' = [cellValue EXCEPT ![reqTicket[p]] = input[p]]
    /\ reqResult' = [reqResult EXCEPT ![p] = OkResult]
    /\ UNCHANGED cellTaken

HelpCompleteDequeue(h, p) ==
    /\ op[p] = "dequeue"
    /\ cellDeqReq[reqTicket[p]] = p
    /\ \/ /\ cellValue[reqTicket[p]] \in Value
          /\ ~cellTaken[reqTicket[p]]
          /\ EarlierSettled(reqTicket[p])
          /\ cellTaken' = [cellTaken EXCEPT ![reqTicket[p]] = TRUE]
          /\ reqResult' =
               [reqResult EXCEPT ![p] = cellValue[reqTicket[p]]]
          /\ UNCHANGED cellValue
       \/ /\ cellValue[reqTicket[p]] = EmptyCell
          /\ enqIndex <= reqTicket[p]
          /\ cellValue' =
               [cellValue EXCEPT ![reqTicket[p]] = SkippedCell]
          /\ reqResult' = [reqResult EXCEPT ![p] = EmptyResult]
          /\ UNCHANGED cellTaken

HelpComplete(h, p) ==
    /\ h \in Thread
    /\ p \in Thread
    /\ claimedBy[p] = h
    /\ reqStage[p] = "installed"
    /\ reqTicket[p] \in Pos
    /\ (HelpCompleteEnqueue(h, p) \/ HelpCompleteDequeue(h, p))
    /\ reqStage' = [reqStage EXCEPT ![p] = "done"]
    /\ UNCHANGED <<phase, op, input, output, ticket, retries, enqIndex,
                   deqIndex, cellEnqReq, cellDeqReq, reqTicket, claimedBy,
                   completed>>

FinishHelped(p) ==
    /\ p \in Thread
    /\ phase[p] = "waiting"
    /\ reqStage[p] = "done"
    /\ output' = [output EXCEPT ![p] = reqResult[p]]
    /\ phase' = [phase EXCEPT ![p] = "complete"]
    /\ completed' = Append(completed, p)
    /\ UNCHANGED <<op, input, ticket, retries, enqIndex, deqIndex, cellValue,
                   cellTaken, cellEnqReq, cellDeqReq, reqStage, reqTicket,
                   reqResult, claimedBy>>

FastResolution(p) ==
    PublishFast(p) \/ TakeFast(p) \/ ObserveEmpty(p) \/
    RetryFast(p) \/ AnnounceSlow(p)

ClaimSome(p) == \E h \in Thread : ClaimRequest(h, p)
HelpReserveSome(p) == \E h \in Thread : HelpReserve(h, p)
HelpInstallOrRetrySome(p) ==
    \E h \in Thread : HelpInstall(h, p) \/ HelpRetry(h, p)
HelpCompleteSome(p) == \E h \in Thread : HelpComplete(h, p)

Next ==
    \/ \E p \in Thread, v \in Value : BeginEnqueue(p, v)
    \/ \E p \in Thread : BeginDequeue(p)
    \/ \E p \in Thread : ReserveEnqueue(p)
    \/ \E p \in Thread : ReserveDequeue(p)
    \/ \E p \in Thread : PublishFast(p)
    \/ \E p \in Thread : TakeFast(p)
    \/ \E p \in Thread : ObserveEmpty(p)
    \/ \E p \in Thread : RetryFast(p)
    \/ \E p \in Thread : AnnounceSlow(p)
    \/ \E h, p \in Thread : ClaimRequest(h, p)
    \/ \E h, p \in Thread : HelpReserve(h, p)
    \/ \E h, p \in Thread : HelpInstall(h, p)
    \/ \E h, p \in Thread : HelpRetry(h, p)
    \/ \E h, p \in Thread : HelpComplete(h, p)
    \/ \E p \in Thread : FinishHelped(p)

Fairness ==
    /\ \A p \in Thread : WF_vars(ReserveEnqueue(p))
    /\ \A p \in Thread : WF_vars(ReserveDequeue(p))
    /\ \A p \in Thread : WF_vars(FastResolution(p))
    /\ \A p \in Thread : WF_vars(ClaimSome(p))
    /\ \A p \in Thread : WF_vars(HelpReserveSome(p))
    /\ \A p \in Thread : WF_vars(HelpInstallOrRetrySome(p))
    /\ \A p \in Thread : WF_vars(HelpCompleteSome(p))
    /\ \A p \in Thread : WF_vars(FinishHelped(p))

Spec == Init /\ [][Next]_vars /\ Fairness

NoDuplicateCompletion ==
    \A i, j \in 1..Len(completed) :
      i # j => completed[i] # completed[j]

SettledPrefix ==
    \A i \in Pos :
      cellTaken[i] =>
        /\ cellValue[i] \in Value
        /\ EarlierSettled(i)

SkippedUntaken ==
    \A i \in Pos : cellValue[i] = SkippedCell => ~cellTaken[i]

InstalledAgreement ==
    /\ \A i \in Pos :
         cellEnqReq[i] # NoThread =>
           /\ op[cellEnqReq[i]] = "enqueue"
           /\ reqTicket[cellEnqReq[i]] = i
    /\ \A i \in Pos :
         cellDeqReq[i] # NoThread =>
           /\ op[cellDeqReq[i]] = "dequeue"
           /\ reqTicket[cellDeqReq[i]] = i

CompletionIntegrity ==
    /\ \A p \in Thread :
         phase[p] = "complete" <=> p \in {completed[i] : i \in 1..Len(completed)}
    /\ \A p \in Thread :
         phase[p] = "complete" /\ op[p] = "enqueue" =>
           /\ output[p] = OkResult
           /\ \E i \in Pos : cellValue[i] = input[p]
    /\ \A p \in Thread :
         phase[p] = "complete" /\ op[p] = "dequeue" /\ output[p] \in Value =>
           \E i \in Pos : cellValue[i] = output[p] /\ cellTaken[i]

RequestIntegrity ==
    /\ \A p \in Thread :
         reqStage[p] \in {"claimed", "reserved", "installed", "done"} =>
           claimedBy[p] \in Thread
    /\ \A p \in Thread :
         reqStage[p] = "done" => reqResult[p] # NoValue

Safety ==
    /\ NoDuplicateCompletion
    /\ SettledPrefix
    /\ SkippedUntaken
    /\ InstalledAgreement
    /\ CompletionIntegrity
    /\ RequestIntegrity

OracleLiveness ==
    \A p \in Thread : (phase[p] # "idle") ~> (phase[p] = "complete")

Liveness == FALSE

StateConstraint ==
    Cardinality({p \in Thread :
                   phase[p] \notin {"idle", "complete"}}) <= MaxActive

=============================================================================
