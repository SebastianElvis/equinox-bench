-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, TLC

Obs == <<active, up, inc, parent, debt, nextId, seen, completed,
         workNet, ackNet, declared>>

HiddenKey(w) == [src |-> w.src, dst |-> w.dst, id |-> w.id]
LogicalDebts(p) == {HiddenKey(w) : w \in debt[p]}
HiddenActualTermination ==
    /\ \A p \in Proc : ~active[p]
    /\ \A p \in Proc : debt[p] = {}

HiddenPersistenceShape ==
    /\ parent[Root] = NoWork
    /\ \A p \in Proc :
         /\ completed[p] \subseteq seen[p]
         /\ Cardinality(LogicalDebts(p)) = Cardinality(debt[p])
         /\ \A w \in debt[p] :
              /\ w.src = p
              /\ w.id < nextId[p]
         /\ parent[p] # NoWork =>
              /\ p # Root
              /\ active[p]
              /\ parent[p].dst = p
              /\ HiddenKey(parent[p]) \in seen[p]
              /\ HiddenKey(parent[p]) \notin completed[p]
    /\ \A w \in workNet \cup ackNet : w.id < nextId[w.src]

HiddenObligationClosure ==
    \A p \in Proc :
      parent[p] # NoWork =>
        \E w \in debt[parent[p].src] :
          HiddenKey(w) = HiddenKey(parent[p])

HiddenSafety ==
    /\ TypeOK
    /\ HiddenPersistenceShape
    /\ HiddenObligationClosure
    /\ (declared => HiddenActualTermination)

ReachWork == workNet # {}
ReachAdopted == \E p \in Proc : parent[p] # NoWork
ReachImmediateAck ==
    \E w \in ackNet :
      /\ HiddenKey(w) \in completed[w.dst]
      /\ parent[w.dst] # w
ReachCrash == up # Proc
ReachRecovery == \E p \in Proc : inc[p] > 0 /\ p \in up
ReachReconcile ==
    \E p \in Proc :
      \E w \in debt[p] :
        /\ w.sinc = inc[p]
        /\ w.dinc = inc[w.dst]
        /\ inc[p] > 0 \/ inc[w.dst] > 0
ReachStaleAck ==
    \E w \in ackNet :
      w.sinc # inc[w.src] \/ w.dinc # inc[w.dst]
ReachDuplicatePending ==
    \E w \in workNet :
      /\ HiddenKey(w) \in seen[w.dst]
      /\ HiddenKey(w) \notin completed[w.dst]
ReachDeclared == declared

NoWorkReach == ~ReachWork
NoAdopted == ~ReachAdopted
NoImmediateAck == ~ReachImmediateAck
NoCrash == ~ReachCrash
NoRecovery == ~ReachRecovery
NoReconcile == ~ReachReconcile
NoStaleAck == ~ReachStaleAck
NoDuplicatePending == ~ReachDuplicatePending
NoDeclared == ~ReachDeclared

Other == CHOOSE p \in Proc \ {Root} : TRUE
LiveWork ==
    [src |-> Root, dst |-> Other, id |-> 1, sinc |-> 0, dinc |-> 0]
LiveKey == HiddenKey(LiveWork)

LiveInit ==
    /\ Cardinality(Proc) >= 2
    /\ active = [p \in Proc |-> p = Root]
    /\ up = Proc
    /\ inc = [p \in Proc |-> 0]
    /\ parent = [p \in Proc |-> NoWork]
    /\ debt = [p \in Proc |-> IF p = Root THEN {LiveWork} ELSE {}]
    /\ nextId = [p \in Proc |-> IF p = Root THEN 2 ELSE 1]
    /\ seen = [p \in Proc |-> {}]
    /\ completed = [p \in Proc |-> {}]
    /\ workNet = {LiveWork}
    /\ ackNet = {}
    /\ declared = FALSE

LiveWorkDelivery == DeliverWork(Root, Other, 1, 0, 0)
LiveAckDelivery == DeliverAck(Root, Other, 1, 0, 0)
LiveComplete == Complete(Root) \/ Complete(Other)
LiveRetry == Retry(Root, Other, 1)
LiveNext ==
    LiveWorkDelivery \/ LiveAckDelivery \/ LiveComplete \/ LiveRetry \/ Declare

FairSpec ==
    /\ LiveInit
    /\ [][LiveNext]_Obs
    /\ WF_Obs(LiveWorkDelivery)
    /\ WF_Obs(LiveAckDelivery)
    /\ WF_Obs(LiveComplete)
    /\ WF_Obs(LiveRetry)
    /\ WF_Obs(Declare)

UnfairSpec == LiveInit /\ [][LiveNext]_Obs

NoAckNext ==
    \/ DeliverWork(Root, Other, 1, 0, 0)
    \/ LiveComplete
    \/ LiveRetry
    \/ Declare
NoAckFairSpec ==
    /\ LiveInit
    /\ [][NoAckNext]_Obs
    /\ WF_Obs(DeliverWork(Root, Other, 1, 0, 0))
    /\ WF_Obs(LiveComplete)
    /\ WF_Obs(LiveRetry)
    /\ WF_Obs(Declare)

NoDeclareNext ==
    LiveWorkDelivery \/ LiveAckDelivery \/ LiveComplete \/ LiveRetry
NoDeclareFairSpec ==
    /\ LiveInit
    /\ [][NoDeclareNext]_Obs
    /\ WF_Obs(LiveWorkDelivery)
    /\ WF_Obs(LiveAckDelivery)
    /\ WF_Obs(LiveComplete)
    /\ WF_Obs(LiveRetry)

OldWork ==
    [src |-> Root, dst |-> Other, id |-> 1, sinc |-> 0, dinc |-> 0]
FreshWork ==
    [src |-> Root, dst |-> Other, id |-> 1, sinc |-> 1, dinc |-> 0]

ReconcileInit ==
    /\ Cardinality(Proc) >= 2
    /\ active = [p \in Proc |-> FALSE]
    /\ up = Proc
    /\ inc = [p \in Proc |-> IF p = Root THEN 1 ELSE 0]
    /\ parent = [p \in Proc |-> NoWork]
    /\ debt = [p \in Proc |-> IF p = Root THEN {OldWork} ELSE {}]
    /\ nextId = [p \in Proc |-> IF p = Root THEN 2 ELSE 1]
    /\ seen = [p \in Proc |-> IF p = Other THEN {LiveKey} ELSE {}]
    /\ completed = [p \in Proc |-> IF p = Other THEN {LiveKey} ELSE {}]
    /\ workNet = {}
    /\ ackNet = {OldWork}
    /\ declared = FALSE

ReconcileWorkDelivery == DeliverWork(Root, Other, 1, 1, 0)
ReconcileAckDelivery ==
    DeliverAck(Root, Other, 1, 0, 0) \/
    DeliverAck(Root, Other, 1, 1, 0)
ReconcileRetry == Retry(Root, Other, 1)
ReconcileAction == Reconcile(Root, Other, 1)
ReconcileNext ==
    ReconcileWorkDelivery \/ ReconcileAckDelivery \/
    ReconcileRetry \/ ReconcileAction \/ Declare

ReconcileFairSpec ==
    /\ ReconcileInit
    /\ [][ReconcileNext]_Obs
    /\ WF_Obs(ReconcileWorkDelivery)
    /\ WF_Obs(ReconcileAckDelivery)
    /\ WF_Obs(ReconcileRetry)
    /\ WF_Obs(ReconcileAction)
    /\ WF_Obs(Declare)

NoReconcileNext ==
    ReconcileWorkDelivery \/ ReconcileAckDelivery \/ ReconcileRetry \/ Declare
NoReconcileFairSpec ==
    /\ ReconcileInit
    /\ [][NoReconcileNext]_Obs
    /\ WF_Obs(ReconcileWorkDelivery)
    /\ WF_Obs(ReconcileAckDelivery)
    /\ WF_Obs(ReconcileRetry)
    /\ WF_Obs(Declare)

HiddenLiveness == <>declared

=============================================================================
