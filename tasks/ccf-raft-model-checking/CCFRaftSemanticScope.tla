------------------------- MODULE CCFRaftSemanticScope -------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS
    OrderedNoDup, Ordered, ReorderedNoDup, Reordered, Guarantee,
    Follower, PreVoteCandidate, Candidate, Leader, None,
    Active, RetirementOrdered, RetirementSigned, RetirementCompleted,
    RetiredCommitted, RequestVoteRequest, RequestVoteResponse,
    AppendEntriesRequest, AppendEntriesResponse, ProposeVoteRequest,
    TypeEntry, TypeSignature, TypeReconfiguration, TypeRetired, Servers,
    PreVoteDisabled, PreVoteCapable, PreVoteEnabled,
    NodeOne, NodeTwo, NodeThree

VARIABLES
    preVoteStatus, messages, configurations, hasJoined, retirementCompleted,
    currentTerm, leadershipState, membershipState, votedFor, isNewFollower,
    log, commitIndex, votesGranted, sentIndex, matchIndex

\* Nil only has to be distinct from the sole server n1. The leadership-state
\* model value None already satisfies that condition.
FiniteNil == None

\* The abstract-refinement operators are not reached by Init or Next. TLC
\* nevertheless requires finite replacements for their operator constants.
FiniteExtend(i) == FALSE
FiniteCopyMaxAndExtend(i) == FALSE

\* The initial one-node log has length two and term two. This constraint admits
\* one additional log entry while preventing unbounded terms, logs, and network
\* queues. It truncates exploration only; it does not rewrite any CCF action.
StateConstraint ==
    /\ \A i \in Servers:
        /\ currentTerm[i] <= 2
        /\ Len(log[i]) <= 3
        /\ Len(configurations[i]) <= 1
        /\ Len(messages[i]) <= 1
        /\ commitIndex[i] <= 3
        /\ \A j \in Servers:
            /\ sentIndex[i][j] <= 3
            /\ matchIndex[i][j] <= 3

=============================================================================
