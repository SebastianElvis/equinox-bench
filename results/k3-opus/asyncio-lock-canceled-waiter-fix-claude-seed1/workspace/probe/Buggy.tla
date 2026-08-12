---------------------------------- MODULE Buggy ----------------------------------
(* The pre-fix variant: immediate acquisition demands an *empty* waiter
   sequence.  Used only to confirm that the all-canceled guard in Solution is
   what repairs the stale-waiter deadlock; not part of the submission. *)
EXTENDS Solution

BuggyAcquire(task) ==
    /\ V2[task] = running
    /\ NoWakeup
    /\ \/ /\ V1 = unlocked
          /\ V3 = <<>>
          /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![task] = acquired]
          /\ UNCHANGED V3
       \/ /\ \/ V1 = locked
             \/ V3 # <<>>
          /\ V2' = [V2 EXCEPT ![task] = waiting]
          /\ V3' = Append(V3, task)
          /\ UNCHANGED V1

BuggyNext ==
    \/ \E task \in Tasks :
         \/ BuggyAcquire(task)
         \/ Cancel(task)
         \/ Release(task)
         \/ WakeUp(task)
    \/ Terminating

BuggySpec ==
    /\ Init
    /\ [][BuggyNext]_vars
    /\ \A t \in Tasks : WF_vars(BuggyAcquire(t))
    /\ \A t \in Tasks : WF_vars(Release(t))
    /\ \A t \in Tasks : WF_vars(WakeUp(t))
==================================================================================
