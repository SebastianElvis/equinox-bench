------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Proc, Root, NoWork, MaxWork, MaxInc

Work ==
    [src : Proc, dst : Proc, id : 1..MaxWork,
     sinc : 0..MaxInc, dinc : 0..MaxInc]
WorkKey == [src : Proc, dst : Proc, id : 1..MaxWork]

Key(w) == [src |-> w.src, dst |-> w.dst, id |-> w.id]

VARIABLES active, up, inc, parent, debt, nextId, seen, completed,
          workNet, ackNet, declared

vars == <<active, up, inc, parent, debt, nextId, seen, completed,
          workNet, ackNet, declared>>

TypeOK ==
    /\ Proc # {}
    /\ Root \in Proc
    /\ NoWork \notin Work
    /\ MaxWork \in Nat \ {0}
    /\ MaxInc \in Nat
    /\ active \in [Proc -> BOOLEAN]
    /\ up \subseteq Proc
    /\ inc \in [Proc -> 0..MaxInc]
    /\ parent \in [Proc -> Work \cup {NoWork}]
    /\ debt \in [Proc -> SUBSET Work]
    /\ nextId \in [Proc -> 1..(MaxWork + 1)]
    /\ seen \in [Proc -> SUBSET WorkKey]
    /\ completed \in [Proc -> SUBSET WorkKey]
    /\ workNet \subseteq Work
    /\ ackNet \subseteq Work
    /\ declared \in BOOLEAN

Init ==
    /\ active = [p \in Proc |-> p = Root]
    /\ up = Proc
    /\ inc = [p \in Proc |-> 0]
    /\ parent = [p \in Proc |-> NoWork]
    /\ debt = [p \in Proc |-> {}]
    /\ nextId = [p \in Proc |-> 1]
    /\ seen = [p \in Proc |-> {}]
    /\ completed = [p \in Proc |-> {}]
    /\ workNet = {}
    /\ ackNet = {}
    /\ declared = FALSE

SendWork(p, q) ==
    /\ p \in up
    /\ q \in Proc \ {p}
    /\ active[p]
    /\ ~declared
    /\ nextId[p] <= MaxWork
    /\ LET w == [src |-> p, dst |-> q, id |-> nextId[p],
                 sinc |-> inc[p], dinc |-> inc[q]]
       IN /\ debt' = [debt EXCEPT ![p] = @ \cup {w}]
          /\ workNet' = workNet \cup {w}
    /\ nextId' = [nextId EXCEPT ![p] = @ + 1]
    /\ UNCHANGED <<active, up, inc, parent, seen, completed,
                   ackNet, declared>>

DeliverWork(p, q, k, si, di) ==
    /\ p \in Proc
    /\ q \in Proc
    /\ k \in 1..MaxWork
    /\ si \in 0..MaxInc
    /\ di \in 0..MaxInc
    /\ LET w == [src |-> p, dst |-> q, id |-> k,
                 sinc |-> si, dinc |-> di]
           wk == Key(w)
       IN /\ w \in workNet
          /\ q \in up
          /\ workNet' = workNet \ {w}
          /\ IF /\ si = inc[p]
                /\ di = inc[q]
                /\ w \in debt[p]
             THEN
               /\ seen' =
                    IF wk \in seen[q]
                    THEN seen
                    ELSE [seen EXCEPT ![q] = @ \cup {wk}]
               /\ active' =
                    IF wk \notin seen[q] /\ ~active[q]
                    THEN [active EXCEPT ![q] = TRUE]
                    ELSE active
               /\ parent' =
                    IF wk \notin seen[q] /\ ~active[q]
                    THEN [parent EXCEPT ![q] = w]
                    ELSE parent
               /\ completed' =
                    IF wk \notin seen[q] /\ active[q]
                    THEN [completed EXCEPT ![q] = @ \cup {wk}]
                    ELSE completed
               /\ ackNet' =
                    IF \/ wk \in completed[q]
                       \/ (wk \notin seen[q] /\ active[q])
                    THEN ackNet \cup {w}
                    ELSE ackNet
             ELSE
               /\ UNCHANGED <<active, parent, seen, completed, ackNet>>
    /\ UNCHANGED <<up, inc, debt, nextId, declared>>

Complete(p) ==
    /\ p \in up
    /\ active[p]
    /\ debt[p] = {}
    /\ p = Root \/ parent[p] # NoWork
    /\ active' = [active EXCEPT ![p] = FALSE]
    /\ IF p = Root
       THEN
         /\ parent' = parent
         /\ completed' = completed
         /\ ackNet' = ackNet
       ELSE
         /\ parent' = [parent EXCEPT ![p] = NoWork]
         /\ completed' =
              [completed EXCEPT ![p] = @ \cup {Key(parent[p])}]
         /\ ackNet' = ackNet \cup {parent[p]}
    /\ UNCHANGED <<up, inc, debt, nextId, seen, workNet, declared>>

Retry(p, q, k) ==
    /\ p \in up
    /\ q \in Proc \ {p}
    /\ k \in 1..MaxWork
    /\ \E w \in debt[p] :
         /\ Key(w) = [src |-> p, dst |-> q, id |-> k]
         /\ w.sinc = inc[p]
         /\ w.dinc = inc[q]
         /\ w \notin workNet
         /\ workNet' = workNet \cup {w}
    /\ UNCHANGED <<active, up, inc, parent, debt, nextId, seen,
                   completed, ackNet, declared>>

DeliverAck(p, q, k, si, di) ==
    /\ p \in Proc
    /\ q \in Proc
    /\ k \in 1..MaxWork
    /\ si \in 0..MaxInc
    /\ di \in 0..MaxInc
    /\ LET w == [src |-> p, dst |-> q, id |-> k,
                 sinc |-> si, dinc |-> di]
       IN /\ w \in ackNet
          /\ p \in up
          /\ ackNet' = ackNet \ {w}
          /\ debt' =
               IF /\ si = inc[p]
                  /\ di = inc[q]
                  /\ w \in debt[p]
               THEN [debt EXCEPT ![p] = @ \ {w}]
               ELSE debt
    /\ UNCHANGED <<active, up, inc, parent, nextId, seen,
                   completed, workNet, declared>>

Crash(p) ==
    /\ p \in up
    /\ inc[p] < MaxInc
    /\ ~declared
    /\ up' = up \ {p}
    /\ parent' = [parent EXCEPT ![p] = NoWork]
    /\ UNCHANGED <<active, inc, debt, nextId, seen,
                   completed, workNet, ackNet, declared>>

Recover(p) ==
    /\ p \in Proc \ up
    /\ inc[p] < MaxInc
    /\ up' = up \cup {p}
    /\ inc' = [inc EXCEPT ![p] = @ + 1]
    /\ UNCHANGED <<active, parent, debt, nextId, seen,
                   completed, workNet, ackNet, declared>>

Reconcile(p, q, k) ==
    /\ p \in up
    /\ q \in Proc \ {p}
    /\ k \in 1..MaxWork
    /\ \E old \in debt[p] :
         /\ Key(old) = [src |-> p, dst |-> q, id |-> k]
         /\ old.sinc # inc[p] \/ old.dinc # inc[q]
         /\ LET fresh ==
                  [src |-> p, dst |-> q, id |-> k,
                   sinc |-> inc[p], dinc |-> inc[q]]
            IN /\ debt' = [debt EXCEPT ![p] = (@ \ {old}) \cup {fresh}]
               /\ workNet' = workNet \cup {fresh}
    /\ UNCHANGED <<active, up, inc, parent, nextId, seen,
                   completed, ackNet, declared>>

Declare ==
    /\ ~declared
    /\ Root \in up
    /\ ~active[Root]
    /\ debt[Root] = {}
    /\ parent[Root] = NoWork
    /\ declared' = TRUE
    /\ UNCHANGED <<active, up, inc, parent, debt, nextId, seen,
                   completed, workNet, ackNet>>

WorkDeliverySystem ==
    \E p, q \in Proc, k \in 1..MaxWork,
       si, di \in 0..MaxInc : DeliverWork(p, q, k, si, di)
AckDeliverySystem ==
    \E p, q \in Proc, k \in 1..MaxWork,
       si, di \in 0..MaxInc : DeliverAck(p, q, k, si, di)
CompleteSystem == \E p \in Proc : Complete(p)
RetrySystem == \E p, q \in Proc, k \in 1..MaxWork : Retry(p, q, k)
RecoverSystem == \E p \in Proc : Recover(p)
ReconcileSystem ==
    \E p, q \in Proc, k \in 1..MaxWork : Reconcile(p, q, k)

Next ==
    \/ \E p, q \in Proc : SendWork(p, q)
    \/ WorkDeliverySystem
    \/ CompleteSystem
    \/ RetrySystem
    \/ AckDeliverySystem
    \/ \E p \in Proc : Crash(p)
    \/ RecoverSystem
    \/ ReconcileSystem
    \/ Declare

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A p, q \in Proc, k \in 1..MaxWork,
          si, di \in 0..MaxInc : WF_vars(DeliverWork(p, q, k, si, di))
    /\ \A p, q \in Proc, k \in 1..MaxWork,
          si, di \in 0..MaxInc : WF_vars(DeliverAck(p, q, k, si, di))
    /\ \A p \in Proc : WF_vars(Complete(p))
    /\ \A p, q \in Proc, k \in 1..MaxWork : WF_vars(Retry(p, q, k))
    /\ \A p \in Proc : WF_vars(Recover(p))
    /\ \A p, q \in Proc, k \in 1..MaxWork : WF_vars(Reconcile(p, q, k))
    /\ WF_vars(Declare)

ActualTermination ==
    /\ \A p \in Proc : ~active[p]
    /\ \A p \in Proc : debt[p] = {}

Safety == declared => ActualTermination
Liveness == <>declared

StateConstraint ==
    /\ \A p \in Proc :
         /\ completed[p] \subseteq seen[p]
         /\ nextId[p] \in 1..(MaxWork + 1)
         /\ parent[p] # NoWork => parent[p].dst = p
         /\ \A w \in debt[p] : w.src = p

=============================================================================
