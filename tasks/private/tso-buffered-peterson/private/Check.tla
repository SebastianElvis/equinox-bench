-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Sequences, FiniteSets, TSO

Obs == <<phase, memoryIntent, memoryVictim, buffer,
         seenIntent, seenVictim, attempts, completed>>

HiddenCounterBalance ==
    \A p \in Thread :
      /\ completed[p] <= attempts[p]
      /\ attempts[p] <= completed[p] + 1
      /\ (phase[p] = "outside") <=> (attempts[p] = completed[p])

HiddenMutualExclusion ==
    Cardinality({p \in Thread : phase[p] = "critical"}) <= 1

HiddenPostFenceDiscipline ==
    \A p \in Thread :
      phase[p] \in {"readIntent", "readVictim", "check", "critical"}
        => buffer[p] = <<>>

HiddenCriticalEvidence ==
    \A p \in Thread :
      phase[p] = "critical" => memoryIntent[p]

HiddenSafety ==
    /\ TypeOK
    /\ \A p \in Thread : Len(buffer[p]) <= 3
    /\ HiddenCounterBalance
    /\ HiddenMutualExclusion
    /\ HiddenPostFenceDiscipline
    /\ HiddenCriticalEvidence

HiddenLiveness ==
    <>(\A p \in Thread : completed[p] = MaxRound)

BufferedExists == \E p \in Thread : buffer[p] # <<>>
FlushedIntentExists == \E p \in Thread : memoryIntent[p]
FenceExists == \E p \in Thread : phase[p] = "fence"
CriticalExists == \E p \in Thread : phase[p] = "critical"
CompletedExists == \E p \in Thread : completed[p] > 0
FullBufferExists == \E p \in Thread : Len(buffer[p]) = 3

NoBuffered == ~BufferedExists
NoFlushedIntent == ~FlushedIntentExists
NoFence == ~FenceExists
NoCritical == ~CriticalExists
NoCompleted == ~CompletedExists
NoFullBuffer == ~FullBufferExists

ProgramActions(p) ==
    Begin(p) \/ BufferIntent(p) \/ BufferVictim(p) \/ PassFence(p) \/
    ReadIntent(p) \/ ReadVictim(p) \/ TryEnter(p) \/ ExitCritical(p)

HiddenRequiredFairness ==
    /\ \A p \in Thread : WF_Obs(ProgramActions(p))
    /\ \A p \in Thread : SF_Obs(Flush(p))

UnfairSpec == Init /\ [][Next]_Obs

NoFlushFairness ==
    \A p \in Thread : WF_Obs(ProgramActions(p))
NoFlushFairSpec == Init /\ [][Next]_Obs /\ NoFlushFairness

NoProgramFairness ==
    \A p \in Thread : SF_Obs(Flush(p))
NoProgramFairSpec == Init /\ [][Next]_Obs /\ NoProgramFairness

=============================================================================
