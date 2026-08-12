--------------------------------- MODULE Probe ---------------------------------
EXTENDS Solution

\* Liveness consequence of the fairness condition.
Prog == \A o \in Object : (o \in V3 /\ V2[o] = O12) ~> (V2[o] /= O12)

\* Reachability probes: each is expected to be VIOLATED.
NoPurge      == \A o \in Object : V2[o] /= O11
NoDelete     == V1 = {}
NoDelPurged  == \A o \in V1 : V2[o] /= O11
NoDelAborted == \A o \in V1 : V2[o] /= O8
NoDelReg     == \A o \in V1 : V2[o] /= O12
NoTarget     == V3 = {}
NoTargetPurged == \A o \in V3 : V2[o] /= O11
NoDelWhileTargetedCompleted == \A o \in V1 : ~(o \in V3 /\ V2[o] = O9)

\* Untargeting occurred (an object left the target set).
NoUntarget == [][V3 \subseteq V3']_vars

\* A bad refinement mapping: the identity projection must fail level 2.
BadO25 == V2
BadL2 == INSTANCE Level2 WITH state <- BadO25, targets <- V3
BadRefinement == BadL2!Spec
=============================================================================
