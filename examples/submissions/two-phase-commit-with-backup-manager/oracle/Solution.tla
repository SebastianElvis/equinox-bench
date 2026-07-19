------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Worker, AllowWorkerFailure, AllowPrimaryFailure

VARIABLES workerState, managerState, primaryFailed

vars == <<workerState, managerState, primaryFailed>>

WorkerStates == {"ready", "certified", "finalized", "cancelled", "unavailable"}
ManagerStates == {"open", "finalize", "cancel", "obscured"}
Terminal == {"finalized", "cancelled", "unavailable"}

TypeOK ==
    /\ Worker # {}
    /\ IsFiniteSet(Worker)
    /\ AllowWorkerFailure \in BOOLEAN
    /\ AllowPrimaryFailure \in BOOLEAN
    /\ workerState \in [Worker -> WorkerStates]
    /\ managerState \in ManagerStates
    /\ primaryFailed \in BOOLEAN

StateConstraint == Cardinality({w \in Worker : workerState[w] = "unavailable"}) <= 1

NoMixedOutcome ==
    ~(/\ \E w \in Worker : workerState[w] = "finalized"
      /\ \E w \in Worker : workerState[w] = "cancelled")

Safety == TypeOK /\ NoMixedOutcome

Init ==
    /\ workerState = [w \in Worker |-> "ready"]
    /\ managerState = "open"
    /\ primaryFailed = FALSE

Certify(w) ==
    /\ w \in Worker
    /\ workerState[w] = "ready"
    /\ workerState' = [workerState EXCEPT ![w] = "certified"]
    /\ UNCHANGED <<managerState, primaryFailed>>

LocalCancel(w) ==
    /\ w \in Worker
    /\ workerState[w] = "ready"
    /\ workerState' = [workerState EXCEPT ![w] = "cancelled"]
    /\ UNCHANGED <<managerState, primaryFailed>>

Stop(w) ==
    /\ w \in Worker
    /\ AllowWorkerFailure
    /\ workerState[w] \in {"ready", "certified"}
    /\ ~\E other \in Worker : workerState[other] = "unavailable"
    /\ workerState' = [workerState EXCEPT ![w] = "unavailable"]
    /\ UNCHANGED <<managerState, primaryFailed>>

PrimaryFinalize ==
    /\ managerState = "open"
    /\ \A w \in Worker : workerState[w] = "certified"
    /\ managerState' = "finalize"
    /\ UNCHANGED <<workerState, primaryFailed>>

PrimaryCancel ==
    /\ managerState = "open"
    /\ \E w \in Worker : workerState[w] \in {"cancelled", "unavailable"}
    /\ ~\E w \in Worker : workerState[w] = "finalized"
    /\ managerState' = "cancel"
    /\ UNCHANGED <<workerState, primaryFailed>>

Obscure ==
    /\ AllowPrimaryFailure
    /\ ~primaryFailed
    /\ managerState \in {"finalize", "cancel"}
    /\ managerState' = "obscured"
    /\ primaryFailed' = TRUE
    /\ UNCHANGED workerState

StandbyFinalize ==
    /\ managerState = "obscured"
    /\ ((\A w \in Worker : workerState[w] = "certified")
          \/ (\E w \in Worker : workerState[w] = "finalized"))
    /\ managerState' = "finalize"
    /\ UNCHANGED <<workerState, primaryFailed>>

StandbyCancel ==
    /\ managerState = "obscured"
    /\ \E w \in Worker : workerState[w] \in {"cancelled", "unavailable"}
    /\ ~\E w \in Worker : workerState[w] = "finalized"
    /\ managerState' = "cancel"
    /\ UNCHANGED <<workerState, primaryFailed>>

ApplyFinalize(w) ==
    /\ w \in Worker
    /\ managerState = "finalize"
    /\ workerState[w] \in {"ready", "certified"}
    /\ workerState' = [workerState EXCEPT ![w] = "finalized"]
    /\ UNCHANGED <<managerState, primaryFailed>>

ApplyCancel(w) ==
    /\ w \in Worker
    /\ managerState = "cancel"
    /\ workerState[w] \in {"ready", "certified"}
    /\ workerState' = [workerState EXCEPT ![w] = "cancelled"]
    /\ UNCHANGED <<managerState, primaryFailed>>

WorkerStep(w) ==
    Certify(w) \/ LocalCancel(w) \/ Stop(w) \/
    ApplyFinalize(w) \/ ApplyCancel(w)

PrimaryStep == PrimaryFinalize \/ PrimaryCancel
StandbyStep == StandbyFinalize \/ StandbyCancel

Next ==
    \/ \E w \in Worker : WorkerStep(w)
    \/ PrimaryStep
    \/ Obscure
    \/ StandbyStep

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A w \in Worker : WF_vars(WorkerStep(w))
    /\ WF_vars(PrimaryStep)
    /\ WF_vars(Obscure)
    /\ WF_vars(StandbyStep)

WorkersTerminate == <>(\A w \in Worker : workerState[w] \in Terminal)
ManagerResolves == <>(managerState \in {"finalize", "cancel"})
Liveness == WorkersTerminate /\ ManagerResolves

=============================================================================
