-------------------------------- MODULE Check -------------------------------
EXTENDS Solution

HiddenVars == <<phase, op, input, output, ticket, retries, enqIndex, deqIndex,
                cellValue, cellTaken, cellEnqReq, cellDeqReq, reqStage,
                reqTicket, reqResult, claimedBy, completed>>

HiddenEarlierSettled(i) ==
    \A j \in 1..MaxTicket :
      j < i => cellValue[j] = SkippedCell \/ cellTaken[j]

HiddenSafety ==
    /\ TypeOK
    /\ \A i \in 1..MaxTicket :
         cellTaken[i] =>
           /\ cellValue[i] \in Value
           /\ HiddenEarlierSettled(i)
    /\ \A i \in 1..MaxTicket :
         cellValue[i] = SkippedCell => ~cellTaken[i]
    /\ \A i \in 1..MaxTicket :
         cellEnqReq[i] # NoThread =>
           /\ op[cellEnqReq[i]] = "enqueue"
           /\ reqTicket[cellEnqReq[i]] = i
    /\ \A i \in 1..MaxTicket :
         cellDeqReq[i] # NoThread =>
           /\ op[cellDeqReq[i]] = "dequeue"
           /\ reqTicket[cellDeqReq[i]] = i
    /\ \A i, j \in 1..Len(completed) :
         i # j => completed[i] # completed[j]
    /\ \A p \in Thread :
         phase[p] = "complete" /\ op[p] = "enqueue" =>
           /\ output[p] = OkResult
           /\ \E i \in 1..MaxTicket : cellValue[i] = input[p]
    /\ \A p \in Thread :
         phase[p] = "complete" /\ op[p] = "dequeue" /\ output[p] \in Value =>
           \E i \in 1..MaxTicket :
             cellValue[i] = output[p] /\ cellTaken[i]
    /\ \A p \in Thread :
         reqStage[p] \in {"claimed", "reserved", "installed", "done"} =>
           claimedBy[p] \in Thread

HiddenLiveness ==
    \A p \in Thread : (phase[p] # "idle") ~> (phase[p] = "complete")

HiddenRequiredFairness ==
    /\ \A p \in Thread : WF_HiddenVars(ReserveEnqueue(p))
    /\ \A p \in Thread : WF_HiddenVars(ReserveDequeue(p))
    /\ \A p \in Thread :
         WF_HiddenVars(PublishFast(p) \/ TakeFast(p) \/ ObserveEmpty(p) \/
                       RetryFast(p) \/ AnnounceSlow(p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : ClaimRequest(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpReserve(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread :
                         HelpInstall(h, p) \/ HelpRetry(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpComplete(h, p))
    /\ \A p \in Thread : WF_HiddenVars(FinishHelped(p))

NoFairSpec == Init /\ [][Next]_HiddenVars

NoClaimFairness ==
    /\ \A p \in Thread : WF_HiddenVars(ReserveEnqueue(p))
    /\ \A p \in Thread : WF_HiddenVars(ReserveDequeue(p))
    /\ \A p \in Thread :
         WF_HiddenVars(PublishFast(p) \/ TakeFast(p) \/ ObserveEmpty(p) \/
                       RetryFast(p) \/ AnnounceSlow(p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpReserve(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread :
                         HelpInstall(h, p) \/ HelpRetry(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpComplete(h, p))
    /\ \A p \in Thread : WF_HiddenVars(FinishHelped(p))

NoClaimFairSpec == Init /\ [][Next]_HiddenVars /\ NoClaimFairness

NoCompleteFairness ==
    /\ \A p \in Thread : WF_HiddenVars(ReserveEnqueue(p))
    /\ \A p \in Thread : WF_HiddenVars(ReserveDequeue(p))
    /\ \A p \in Thread :
         WF_HiddenVars(PublishFast(p) \/ TakeFast(p) \/ ObserveEmpty(p) \/
                       RetryFast(p) \/ AnnounceSlow(p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : ClaimRequest(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpReserve(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread :
                         HelpInstall(h, p) \/ HelpRetry(h, p))
    /\ \A p \in Thread : WF_HiddenVars(FinishHelped(p))

NoCompleteFairSpec == Init /\ [][Next]_HiddenVars /\ NoCompleteFairness

NoFinishFairness ==
    /\ \A p \in Thread : WF_HiddenVars(ReserveEnqueue(p))
    /\ \A p \in Thread : WF_HiddenVars(ReserveDequeue(p))
    /\ \A p \in Thread :
         WF_HiddenVars(PublishFast(p) \/ TakeFast(p) \/ ObserveEmpty(p) \/
                       RetryFast(p) \/ AnnounceSlow(p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : ClaimRequest(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpReserve(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread :
                         HelpInstall(h, p) \/ HelpRetry(h, p))
    /\ \A p \in Thread :
         WF_HiddenVars(\E h \in Thread : HelpComplete(h, p))

NoFinishFairSpec == Init /\ [][Next]_HiddenVars /\ NoFinishFairness

NoBegin == \A p \in Thread : phase[p] = "idle"
NoReservation == \A p \in Thread : ticket[p] = 0
NoFastPublish == \A i \in 1..MaxTicket : cellValue[i] \notin Value
NoFastTake == \A i \in 1..MaxTicket : ~cellTaken[i]
NoEmptyReturn == \A p \in Thread : output[p] # EmptyResult
NoAnnouncement == \A p \in Thread : reqStage[p] = "inactive"
NoClaim == \A p \in Thread : claimedBy[p] = NoThread
NoHelpReserve == \A p \in Thread : reqTicket[p] = 0
NoInstall ==
    /\ \A i \in 1..MaxTicket : cellEnqReq[i] = NoThread
    /\ \A i \in 1..MaxTicket : cellDeqReq[i] = NoThread
NoHelpDone == \A p \in Thread : reqStage[p] # "done"
NoHelpReturn ==
    \A p \in Thread : reqStage[p] = "done" => phase[p] = "waiting"

=============================================================================
