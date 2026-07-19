------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Worker, AllowWorkerFailure, AllowPrimaryFailure

(*
--algorithm EvidenceCompletion {
variables
  workerState = [w \in Worker |-> "ready"],
  managerState = "open",
  primaryFailed = FALSE;

define {
  WorkerStates == {"ready", "certified", "finalized", "cancelled", "unavailable"}
  ManagerStates == {"open", "finalize", "cancel", "obscured"}
  Terminal == {"finalized", "cancelled", "unavailable"}
}

fair process (Certifier \in {<<"certify", w>> : w \in Worker}) {
PCCertify:
  await workerState[self[2]] = "ready";
  workerState[self[2]] := "certified";
  goto PCCertify;
}

fair process (Canceller \in {<<"cancel-local", w>> : w \in Worker}) {
PCLocalCancel:
  await workerState[self[2]] = "ready";
  workerState[self[2]] := "cancelled";
  goto PCLocalCancel;
}

fair process (Stopper \in {<<"stop", w>> : w \in Worker}) {
PCStop:
  await AllowWorkerFailure
        /\ workerState[self[2]] \in {"ready", "certified"}
        /\ ~\E other \in Worker : workerState[other] = "unavailable";
  workerState[self[2]] := "unavailable";
  goto PCStop;
}

fair process (PrimaryFinalizer = <<"primary-finalize">>) {
PCPrimaryFinalize:
  await managerState = "open"
        /\ \A w \in Worker : workerState[w] = "certified";
  managerState := "finalize";
  goto PCPrimaryFinalize;
}

fair process (PrimaryCanceller = <<"primary-cancel">>) {
PCPrimaryCancel:
  await managerState = "open"
        /\ (\E w \in Worker :
              workerState[w] \in {"cancelled", "unavailable"})
        /\ ~(\E w \in Worker : workerState[w] = "finalized");
  managerState := "cancel";
  goto PCPrimaryCancel;
}

fair process (Obscurer = <<"obscure">>) {
PCObscure:
  await AllowPrimaryFailure
        /\ ~primaryFailed
        /\ managerState \in {"finalize", "cancel"};
  managerState := "obscured";
  primaryFailed := TRUE;
  goto PCObscure;
}

fair process (StandbyFinalizer = <<"standby-finalize">>) {
PCStandbyFinalize:
  await managerState = "obscured"
        /\ ((\A w \in Worker : workerState[w] = "certified")
             \/ (\E w \in Worker : workerState[w] = "finalized"));
  managerState := "finalize";
  goto PCStandbyFinalize;
}

fair process (StandbyCanceller = <<"standby-cancel">>) {
PCStandbyCancel:
  await managerState = "obscured"
        /\ (\E w \in Worker :
              workerState[w] \in {"cancelled", "unavailable"})
        /\ ~(\E w \in Worker : workerState[w] = "finalized");
  managerState := "cancel";
  goto PCStandbyCancel;
}

fair process (FinalizeApplier \in {<<"apply-finalize", w>> : w \in Worker}) {
PCApplyFinalize:
  await managerState = "finalize"
        /\ workerState[self[2]] \in {"ready", "certified"};
  workerState[self[2]] := "finalized";
  goto PCApplyFinalize;
}

fair process (CancelApplier \in {<<"apply-cancel", w>> : w \in Worker}) {
PCApplyCancel:
  await managerState = "cancel"
        /\ workerState[self[2]] \in {"ready", "certified"};
  workerState[self[2]] := "cancelled";
  goto PCApplyCancel;
}
}
*)
\* BEGIN TRANSLATION (chksum(pcal) = "7ad9fcc7" /\ chksum(tla) = "39006ec4")
VARIABLES workerState, managerState, primaryFailed, pc

(* define statement *)
WorkerStates == {"ready", "certified", "finalized", "cancelled", "unavailable"}
ManagerStates == {"open", "finalize", "cancel", "obscured"}
Terminal == {"finalized", "cancelled", "unavailable"}


vars == << workerState, managerState, primaryFailed, pc >>

ProcSet == ({<<"certify", w>> : w \in Worker}) \cup ({<<"cancel-local", w>> : w \in Worker}) \cup ({<<"stop", w>> : w \in Worker}) \cup {<<"primary-finalize">>} \cup {<<"primary-cancel">>} \cup {<<"obscure">>} \cup {<<"standby-finalize">>} \cup {<<"standby-cancel">>} \cup ({<<"apply-finalize", w>> : w \in Worker}) \cup ({<<"apply-cancel", w>> : w \in Worker})

Init == (* Global variables *)
        /\ workerState = [w \in Worker |-> "ready"]
        /\ managerState = "open"
        /\ primaryFailed = FALSE
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"certify", w>> : w \in Worker} -> "PCCertify"
                                        [] self \in {<<"cancel-local", w>> : w \in Worker} -> "PCLocalCancel"
                                        [] self \in {<<"stop", w>> : w \in Worker} -> "PCStop"
                                        [] self = <<"primary-finalize">> -> "PCPrimaryFinalize"
                                        [] self = <<"primary-cancel">> -> "PCPrimaryCancel"
                                        [] self = <<"obscure">> -> "PCObscure"
                                        [] self = <<"standby-finalize">> -> "PCStandbyFinalize"
                                        [] self = <<"standby-cancel">> -> "PCStandbyCancel"
                                        [] self \in {<<"apply-finalize", w>> : w \in Worker} -> "PCApplyFinalize"
                                        [] self \in {<<"apply-cancel", w>> : w \in Worker} -> "PCApplyCancel"]

PCCertify(self) == /\ pc[self] = "PCCertify"
                   /\ workerState[self[2]] = "ready"
                   /\ workerState' = [workerState EXCEPT ![self[2]] = "certified"]
                   /\ pc' = [pc EXCEPT ![self] = "PCCertify"]
                   /\ UNCHANGED << managerState, primaryFailed >>

Certifier(self) == PCCertify(self)

PCLocalCancel(self) == /\ pc[self] = "PCLocalCancel"
                       /\ workerState[self[2]] = "ready"
                       /\ workerState' = [workerState EXCEPT ![self[2]] = "cancelled"]
                       /\ pc' = [pc EXCEPT ![self] = "PCLocalCancel"]
                       /\ UNCHANGED << managerState, primaryFailed >>

Canceller(self) == PCLocalCancel(self)

PCStop(self) == /\ pc[self] = "PCStop"
                /\ AllowWorkerFailure
                   /\ workerState[self[2]] \in {"ready", "certified"}
                   /\ ~\E other \in Worker : workerState[other] = "unavailable"
                /\ workerState' = [workerState EXCEPT ![self[2]] = "unavailable"]
                /\ pc' = [pc EXCEPT ![self] = "PCStop"]
                /\ UNCHANGED << managerState, primaryFailed >>

Stopper(self) == PCStop(self)

PCPrimaryFinalize == /\ pc[<<"primary-finalize">>] = "PCPrimaryFinalize"
                     /\ managerState = "open"
                        /\ \A w \in Worker : workerState[w] = "certified"
                     /\ managerState' = "finalize"
                     /\ pc' = [pc EXCEPT ![<<"primary-finalize">>] = "PCPrimaryFinalize"]
                     /\ UNCHANGED << workerState, primaryFailed >>

PrimaryFinalizer == PCPrimaryFinalize

PCPrimaryCancel == /\ pc[<<"primary-cancel">>] = "PCPrimaryCancel"
                   /\ managerState = "open"
                      /\ (\E w \in Worker :
                            workerState[w] \in {"cancelled", "unavailable"})
                      /\ ~(\E w \in Worker : workerState[w] = "finalized")
                   /\ managerState' = "cancel"
                   /\ pc' = [pc EXCEPT ![<<"primary-cancel">>] = "PCPrimaryCancel"]
                   /\ UNCHANGED << workerState, primaryFailed >>

PrimaryCanceller == PCPrimaryCancel

PCObscure == /\ pc[<<"obscure">>] = "PCObscure"
             /\ AllowPrimaryFailure
                /\ ~primaryFailed
                /\ managerState \in {"finalize", "cancel"}
             /\ managerState' = "obscured"
             /\ primaryFailed' = TRUE
             /\ pc' = [pc EXCEPT ![<<"obscure">>] = "PCObscure"]
             /\ UNCHANGED workerState

Obscurer == PCObscure

PCStandbyFinalize == /\ pc[<<"standby-finalize">>] = "PCStandbyFinalize"
                     /\ managerState = "obscured"
                        /\ ((\A w \in Worker : workerState[w] = "certified")
                             \/ (\E w \in Worker : workerState[w] = "finalized"))
                     /\ managerState' = "finalize"
                     /\ pc' = [pc EXCEPT ![<<"standby-finalize">>] = "PCStandbyFinalize"]
                     /\ UNCHANGED << workerState, primaryFailed >>

StandbyFinalizer == PCStandbyFinalize

PCStandbyCancel == /\ pc[<<"standby-cancel">>] = "PCStandbyCancel"
                   /\ managerState = "obscured"
                      /\ (\E w \in Worker :
                            workerState[w] \in {"cancelled", "unavailable"})
                      /\ ~(\E w \in Worker : workerState[w] = "finalized")
                   /\ managerState' = "cancel"
                   /\ pc' = [pc EXCEPT ![<<"standby-cancel">>] = "PCStandbyCancel"]
                   /\ UNCHANGED << workerState, primaryFailed >>

StandbyCanceller == PCStandbyCancel

PCApplyFinalize(self) == /\ pc[self] = "PCApplyFinalize"
                         /\ managerState = "finalize"
                            /\ workerState[self[2]] \in {"ready", "certified"}
                         /\ workerState' = [workerState EXCEPT ![self[2]] = "finalized"]
                         /\ pc' = [pc EXCEPT ![self] = "PCApplyFinalize"]
                         /\ UNCHANGED << managerState, primaryFailed >>

FinalizeApplier(self) == PCApplyFinalize(self)

PCApplyCancel(self) == /\ pc[self] = "PCApplyCancel"
                       /\ managerState = "cancel"
                          /\ workerState[self[2]] \in {"ready", "certified"}
                       /\ workerState' = [workerState EXCEPT ![self[2]] = "cancelled"]
                       /\ pc' = [pc EXCEPT ![self] = "PCApplyCancel"]
                       /\ UNCHANGED << managerState, primaryFailed >>

CancelApplier(self) == PCApplyCancel(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == PrimaryFinalizer \/ PrimaryCanceller \/ Obscurer
           \/ StandbyFinalizer \/ StandbyCanceller
           \/ (\E self \in {<<"certify", w>> : w \in Worker}: Certifier(self))
           \/ (\E self \in {<<"cancel-local", w>> : w \in Worker}: Canceller(self))
           \/ (\E self \in {<<"stop", w>> : w \in Worker}: Stopper(self))
           \/ (\E self \in {<<"apply-finalize", w>> : w \in Worker}: FinalizeApplier(self))
           \/ (\E self \in {<<"apply-cancel", w>> : w \in Worker}: CancelApplier(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"certify", w>> : w \in Worker} : WF_vars(Certifier(self))
        /\ \A self \in {<<"cancel-local", w>> : w \in Worker} : WF_vars(Canceller(self))
        /\ \A self \in {<<"stop", w>> : w \in Worker} : WF_vars(Stopper(self))
        /\ WF_vars(PrimaryFinalizer)
        /\ WF_vars(PrimaryCanceller)
        /\ WF_vars(Obscurer)
        /\ WF_vars(StandbyFinalizer)
        /\ WF_vars(StandbyCanceller)
        /\ \A self \in {<<"apply-finalize", w>> : w \in Worker} : WF_vars(FinalizeApplier(self))
        /\ \A self \in {<<"apply-cancel", w>> : w \in Worker} : WF_vars(CancelApplier(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION 

\* The exact public API and diagnostics follow the generated translation.

Certify(w) ==
    /\ w \in Worker
    /\ PCCertify(<<"certify", w>>)

LocalCancel(w) ==
    /\ w \in Worker
    /\ PCLocalCancel(<<"cancel-local", w>>)

Stop(w) ==
    /\ w \in Worker
    /\ PCStop(<<"stop", w>>)

PrimaryFinalize == PCPrimaryFinalize
PrimaryCancel == PCPrimaryCancel
Obscure == PCObscure
StandbyFinalize == PCStandbyFinalize
StandbyCancel == PCStandbyCancel

ApplyFinalize(w) ==
    /\ w \in Worker
    /\ PCApplyFinalize(<<"apply-finalize", w>>)

ApplyCancel(w) ==
    /\ w \in Worker
    /\ PCApplyCancel(<<"apply-cancel", w>>)

TypeOK ==
    /\ Worker # {}
    /\ IsFiniteSet(Worker)
    /\ AllowWorkerFailure \in BOOLEAN
    /\ AllowPrimaryFailure \in BOOLEAN
    /\ workerState \in [Worker -> WorkerStates]
    /\ managerState \in ManagerStates
    /\ primaryFailed \in BOOLEAN

StateConstraint ==
    Cardinality({w \in Worker : workerState[w] = "unavailable"}) <= 1

NoMixedOutcome ==
    ~(/\ \E w \in Worker : workerState[w] = "finalized"
      /\ \E w \in Worker : workerState[w] = "cancelled")

Safety == TypeOK /\ NoMixedOutcome

WorkersTerminate == <>(\A w \in Worker : workerState[w] \in Terminal)
ManagerResolves == <>(managerState \in {"finalize", "cancel"})
Liveness == WorkersTerminate /\ ManagerResolves

=============================================================================
