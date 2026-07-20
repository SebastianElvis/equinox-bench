------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Proc, Root, NoWork, MaxWork, MaxInc

Work ==
    [src : Proc, dst : Proc, id : 1..MaxWork,
     sinc : 0..MaxInc, dinc : 0..MaxInc]
WorkKey == [src : Proc, dst : Proc, id : 1..MaxWork]

Key(w) == [src |-> w.src, dst |-> w.dst, id |-> w.id]

Senders == {<<"send", p, q>> : p, q \in Proc}
WorkDeliverers ==
    {<<"deliver-work", p, q, k, si, di>> :
       p, q \in Proc, k \in 1..MaxWork, si, di \in 0..MaxInc}
Completers == {<<"complete", p>> : p \in Proc}
Retriers ==
    {<<"retry", p, q, k>> : p, q \in Proc, k \in 1..MaxWork}
AckDeliverers ==
    {<<"deliver-ack", p, q, k, si, di>> :
       p, q \in Proc, k \in 1..MaxWork, si, di \in 0..MaxInc}
Crashers == {<<"crash", p>> : p \in Proc}
Recoverers == {<<"recover", p>> : p \in Proc}
Reconcilers ==
    {<<"reconcile", p, q, k>> : p, q \in Proc, k \in 1..MaxWork}
Declarers == {"declare"}

(* --algorithm IncarnationFencedTermination {
variables
  active = [p \in Proc |-> p = Root],
  up = Proc,
  inc = [p \in Proc |-> 0],
  parent = [p \in Proc |-> NoWork],
  debt = [p \in Proc |-> {}],
  nextId = [p \in Proc |-> 1],
  seen = [p \in Proc |-> {}],
  completed = [p \in Proc |-> {}],
  workNet = {},
  ackNet = {},
  declared = FALSE;

process (Sender \in Senders) {
SendWorkLoop:
  while (TRUE) {
    await self[2] \in up
          /\ self[3] \in Proc \ {self[2]}
          /\ active[self[2]]
          /\ ~declared
          /\ nextId[self[2]] <= MaxWork;
    with (w =
      [src |-> self[2], dst |-> self[3], id |-> nextId[self[2]],
       sinc |-> inc[self[2]], dinc |-> inc[self[3]]]) {
      debt[self[2]] := debt[self[2]] \cup {w} ||
      workNet := workNet \cup {w} ||
      nextId[self[2]] := nextId[self[2]] + 1;
    };
  };
}

fair process (WorkDeliverer \in WorkDeliverers) {
DeliverWorkLoop:
  while (TRUE) {
    with (w =
      [src |-> self[2], dst |-> self[3], id |-> self[4],
       sinc |-> self[5], dinc |-> self[6]]) {
      await w \in workNet /\ self[3] \in up;
      workNet := workNet \ {w};
      if (self[5] = inc[self[2]]
          /\ self[6] = inc[self[3]]
          /\ w \in debt[self[2]]) {
        seen[self[3]] :=
          IF Key(w) \in seen[self[3]]
          THEN seen[self[3]]
          ELSE seen[self[3]] \cup {Key(w)} ||
        active[self[3]] :=
          IF Key(w) \notin seen[self[3]] /\ ~active[self[3]]
          THEN TRUE
          ELSE active[self[3]] ||
        parent[self[3]] :=
          IF Key(w) \notin seen[self[3]] /\ ~active[self[3]]
          THEN w
          ELSE parent[self[3]] ||
        completed[self[3]] :=
          IF Key(w) \notin seen[self[3]] /\ active[self[3]]
          THEN completed[self[3]] \cup {Key(w)}
          ELSE completed[self[3]] ||
        ackNet :=
          IF Key(w) \in completed[self[3]]
             \/ (Key(w) \notin seen[self[3]] /\ active[self[3]])
          THEN ackNet \cup {w}
          ELSE ackNet;
      };
    };
  };
}

fair process (Completer \in Completers) {
CompleteLoop:
  while (TRUE) {
    await self[2] \in up
          /\ active[self[2]]
          /\ debt[self[2]] = {}
          /\ (self[2] = Root \/ parent[self[2]] # NoWork);
    active[self[2]] := FALSE;
    if (self[2] # Root) {
      completed[self[2]] :=
        completed[self[2]] \cup {Key(parent[self[2]])} ||
      ackNet := ackNet \cup {parent[self[2]]} ||
      parent[self[2]] := NoWork;
    };
  };
}

fair process (Retrier \in Retriers) {
RetryLoop:
  while (TRUE) {
    await self[2] \in up
          /\ self[3] \in Proc \ {self[2]}
          /\ \E w \in debt[self[2]] :
               /\ Key(w) =
                    [src |-> self[2], dst |-> self[3], id |-> self[4]]
               /\ w.sinc = inc[self[2]]
               /\ w.dinc = inc[self[3]]
               /\ w \notin workNet;
    with (w \in
      {candidate \in debt[self[2]] :
         /\ Key(candidate) =
              [src |-> self[2], dst |-> self[3], id |-> self[4]]
         /\ candidate.sinc = inc[self[2]]
         /\ candidate.dinc = inc[self[3]]
         /\ candidate \notin workNet}) {
      workNet := workNet \cup {w};
    };
  };
}

fair process (AckDeliverer \in AckDeliverers) {
DeliverAckLoop:
  while (TRUE) {
    with (w =
      [src |-> self[2], dst |-> self[3], id |-> self[4],
       sinc |-> self[5], dinc |-> self[6]]) {
      await w \in ackNet /\ self[2] \in up;
      ackNet := ackNet \ {w} ||
      debt[self[2]] :=
        IF self[5] = inc[self[2]]
           /\ self[6] = inc[self[3]]
           /\ w \in debt[self[2]]
        THEN debt[self[2]] \ {w}
        ELSE debt[self[2]];
    };
  };
}

process (Crasher \in Crashers) {
CrashLoop:
  while (TRUE) {
    await self[2] \in up
          /\ inc[self[2]] < MaxInc
          /\ ~declared;
    up := up \ {self[2]};
  };
}

fair process (Recoverer \in Recoverers) {
RecoverLoop:
  while (TRUE) {
    await self[2] \in Proc \ up
          /\ inc[self[2]] < MaxInc;
    up := up \cup {self[2]} ||
    inc[self[2]] := inc[self[2]] + 1;
  };
}

fair process (Reconciler \in Reconcilers) {
ReconcileLoop:
  while (TRUE) {
    await self[2] \in up
          /\ self[3] \in Proc \ {self[2]}
          /\ \E old \in debt[self[2]] :
               /\ Key(old) =
                    [src |-> self[2], dst |-> self[3], id |-> self[4]]
               /\ old.sinc # inc[self[2]] \/ old.dinc # inc[self[3]];
    with (old \in
      {candidate \in debt[self[2]] :
         /\ Key(candidate) =
              [src |-> self[2], dst |-> self[3], id |-> self[4]]
         /\ candidate.sinc # inc[self[2]]
            \/ candidate.dinc # inc[self[3]]}) {
      with (fresh =
        [src |-> self[2], dst |-> self[3], id |-> self[4],
         sinc |-> inc[self[2]], dinc |-> inc[self[3]]]) {
        debt[self[2]] := (debt[self[2]] \ {old}) \cup {fresh} ||
        workNet := workNet \cup {fresh};
      };
    };
  };
}

fair process (Declarer \in Declarers) {
DeclareLoop:
  while (TRUE) {
    await ~declared
          /\ Root \in up
          /\ ~active[Root]
          /\ debt[Root] = {}
          /\ parent[Root] = NoWork;
    declared := TRUE;
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "f70991c5" /\ chksum(tla) = "edcd867d")
VARIABLES active, up, inc, parent, debt, nextId, seen, completed, workNet, 
          ackNet, declared

vars == << active, up, inc, parent, debt, nextId, seen, completed, workNet, 
           ackNet, declared >>

ProcSet == (Senders) \cup (WorkDeliverers) \cup (Completers) \cup (Retriers) \cup (AckDeliverers) \cup (Crashers) \cup (Recoverers) \cup (Reconcilers) \cup (Declarers)

Init == (* Global variables *)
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

Sender(self) == /\ self[2] \in up
                   /\ self[3] \in Proc \ {self[2]}
                   /\ active[self[2]]
                   /\ ~declared
                   /\ nextId[self[2]] <= MaxWork
                /\ LET w == [src |-> self[2], dst |-> self[3], id |-> nextId[self[2]],
                             sinc |-> inc[self[2]], dinc |-> inc[self[3]]] IN
                     /\ debt' = [debt EXCEPT ![self[2]] = debt[self[2]] \cup {w}]
                     /\ nextId' = [nextId EXCEPT ![self[2]] = nextId[self[2]] + 1]
                     /\ workNet' = (workNet \cup {w})
                /\ UNCHANGED << active, up, inc, parent, seen, completed, 
                                ackNet, declared >>

WorkDeliverer(self) == /\ LET w == [src |-> self[2], dst |-> self[3], id |-> self[4],
                                    sinc |-> self[5], dinc |-> self[6]] IN
                            /\ w \in workNet /\ self[3] \in up
                            /\ workNet' = workNet \ {w}
                            /\ IF self[5] = inc[self[2]]
                                  /\ self[6] = inc[self[3]]
                                  /\ w \in debt[self[2]]
                                  THEN /\ /\ ackNet' = (IF Key(w) \in completed[self[3]]
                                                           \/ (Key(w) \notin seen[self[3]] /\ active[self[3]])
                                                        THEN ackNet \cup {w}
                                                        ELSE ackNet)
                                          /\ active' = [active EXCEPT ![self[3]] = IF Key(w) \notin seen[self[3]] /\ ~active[self[3]]
                                                                                   THEN TRUE
                                                                                   ELSE active[self[3]]]
                                          /\ completed' = [completed EXCEPT ![self[3]] = IF Key(w) \notin seen[self[3]] /\ active[self[3]]
                                                                                         THEN completed[self[3]] \cup {Key(w)}
                                                                                         ELSE completed[self[3]]]
                                          /\ parent' = [parent EXCEPT ![self[3]] = IF Key(w) \notin seen[self[3]] /\ ~active[self[3]]
                                                                                   THEN w
                                                                                   ELSE parent[self[3]]]
                                          /\ seen' = [seen EXCEPT ![self[3]] = IF Key(w) \in seen[self[3]]
                                                                               THEN seen[self[3]]
                                                                               ELSE seen[self[3]] \cup {Key(w)}]
                                  ELSE /\ TRUE
                                       /\ UNCHANGED << active, parent, seen, 
                                                       completed, ackNet >>
                       /\ UNCHANGED << up, inc, debt, nextId, declared >>

Completer(self) == /\ self[2] \in up
                      /\ active[self[2]]
                      /\ debt[self[2]] = {}
                      /\ (self[2] = Root \/ parent[self[2]] # NoWork)
                   /\ active' = [active EXCEPT ![self[2]] = FALSE]
                   /\ IF self[2] # Root
                         THEN /\ /\ ackNet' = (ackNet \cup {parent[self[2]]})
                                 /\ completed' = [completed EXCEPT ![self[2]] = completed[self[2]] \cup {Key(parent[self[2]])}]
                                 /\ parent' = [parent EXCEPT ![self[2]] = NoWork]
                         ELSE /\ TRUE
                              /\ UNCHANGED << parent, completed, ackNet >>
                   /\ UNCHANGED << up, inc, debt, nextId, seen, workNet, 
                                   declared >>

Retrier(self) == /\ self[2] \in up
                    /\ self[3] \in Proc \ {self[2]}
                    /\ \E w \in debt[self[2]] :
                         /\ Key(w) =
                              [src |-> self[2], dst |-> self[3], id |-> self[4]]
                         /\ w.sinc = inc[self[2]]
                         /\ w.dinc = inc[self[3]]
                         /\ w \notin workNet
                 /\ \E w \in {candidate \in debt[self[2]] :
                                /\ Key(candidate) =
                                     [src |-> self[2], dst |-> self[3], id |-> self[4]]
                                /\ candidate.sinc = inc[self[2]]
                                /\ candidate.dinc = inc[self[3]]
                                /\ candidate \notin workNet}:
                      workNet' = (workNet \cup {w})
                 /\ UNCHANGED << active, up, inc, parent, debt, nextId, seen, 
                                 completed, ackNet, declared >>

AckDeliverer(self) == /\ LET w == [src |-> self[2], dst |-> self[3], id |-> self[4],
                                   sinc |-> self[5], dinc |-> self[6]] IN
                           /\ w \in ackNet /\ self[2] \in up
                           /\ /\ ackNet' = ackNet \ {w}
                              /\ debt' = [debt EXCEPT ![self[2]] = IF self[5] = inc[self[2]]
                                                                      /\ self[6] = inc[self[3]]
                                                                      /\ w \in debt[self[2]]
                                                                   THEN debt[self[2]] \ {w}
                                                                   ELSE debt[self[2]]]
                      /\ UNCHANGED << active, up, inc, parent, nextId, seen, 
                                      completed, workNet, declared >>

Crasher(self) == /\ self[2] \in up
                    /\ inc[self[2]] < MaxInc
                    /\ ~declared
                 /\ up' = up \ {self[2]}
                 /\ UNCHANGED << active, inc, parent, debt, nextId, seen, 
                                 completed, workNet, ackNet, declared >>

Recoverer(self) == /\ self[2] \in Proc \ up
                      /\ inc[self[2]] < MaxInc
                   /\ /\ inc' = [inc EXCEPT ![self[2]] = inc[self[2]] + 1]
                      /\ up' = (up \cup {self[2]})
                   /\ UNCHANGED << active, parent, debt, nextId, seen, 
                                   completed, workNet, ackNet, declared >>

Reconciler(self) == /\ self[2] \in up
                       /\ self[3] \in Proc \ {self[2]}
                       /\ \E old \in debt[self[2]] :
                            /\ Key(old) =
                                 [src |-> self[2], dst |-> self[3], id |-> self[4]]
                            /\ old.sinc # inc[self[2]] \/ old.dinc # inc[self[3]]
                    /\ \E old \in {candidate \in debt[self[2]] :
                                     /\ Key(candidate) =
                                          [src |-> self[2], dst |-> self[3], id |-> self[4]]
                                     /\ candidate.sinc # inc[self[2]]
                                        \/ candidate.dinc # inc[self[3]]}:
                         LET fresh == [src |-> self[2], dst |-> self[3], id |-> self[4],
                                       sinc |-> inc[self[2]], dinc |-> inc[self[3]]] IN
                           /\ debt' = [debt EXCEPT ![self[2]] = (debt[self[2]] \ {old}) \cup {fresh}]
                           /\ workNet' = (workNet \cup {fresh})
                    /\ UNCHANGED << active, up, inc, parent, nextId, seen, 
                                    completed, ackNet, declared >>

Declarer(self) == /\ ~declared
                     /\ Root \in up
                     /\ ~active[Root]
                     /\ debt[Root] = {}
                     /\ parent[Root] = NoWork
                  /\ declared' = TRUE
                  /\ UNCHANGED << active, up, inc, parent, debt, nextId, seen, 
                                  completed, workNet, ackNet >>

Next == (\E self \in Senders: Sender(self))
           \/ (\E self \in WorkDeliverers: WorkDeliverer(self))
           \/ (\E self \in Completers: Completer(self))
           \/ (\E self \in Retriers: Retrier(self))
           \/ (\E self \in AckDeliverers: AckDeliverer(self))
           \/ (\E self \in Crashers: Crasher(self))
           \/ (\E self \in Recoverers: Recoverer(self))
           \/ (\E self \in Reconcilers: Reconciler(self))
           \/ (\E self \in Declarers: Declarer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in WorkDeliverers : WF_vars(WorkDeliverer(self))
        /\ \A self \in Completers : WF_vars(Completer(self))
        /\ \A self \in Retriers : WF_vars(Retrier(self))
        /\ \A self \in AckDeliverers : WF_vars(AckDeliverer(self))
        /\ \A self \in Recoverers : WF_vars(Recoverer(self))
        /\ \A self \in Reconcilers : WF_vars(Reconciler(self))
        /\ \A self \in Declarers : WF_vars(Declarer(self))

\* END TRANSLATION 

\* The pinned PlusCal translator inserts the executable state machine here.
\* Public wrappers below project generated process identifiers onto the exact
\* evaluator-visible action signatures.

Vars == vars

SendWork(p, q) == Sender(<<"send", p, q>>)

DeliverWork(p, q, k, si, di) ==
    WorkDeliverer(<<"deliver-work", p, q, k, si, di>>)

Complete(p) == Completer(<<"complete", p>>)

Retry(p, q, k) == Retrier(<<"retry", p, q, k>>)

DeliverAck(p, q, k, si, di) ==
    AckDeliverer(<<"deliver-ack", p, q, k, si, di>>)

Crash(p) == Crasher(<<"crash", p>>)

Recover(p) == Recoverer(<<"recover", p>>)

Reconcile(p, q, k) == Reconciler(<<"reconcile", p, q, k>>)

Declare == Declarer("declare")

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
