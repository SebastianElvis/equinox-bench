------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TSO

CONSTANTS Thread, None, MaxRound

ASSUME /\ Cardinality(Thread) = 2
       /\ None \notin Thread
       /\ MaxRound \in Nat \ {0}

VARIABLES phase, memoryIntent, memoryVictim, buffer,
          seenIntent, seenVictim, attempts, completed

vars == <<phase, memoryIntent, memoryVictim, buffer,
          seenIntent, seenVictim, attempts, completed>>

Phase ==
    {"outside", "storeIntent", "storeVictim", "fence",
     "readIntent", "readVictim", "check", "critical"}
MaybeThread == Thread \cup {None}
WriteRecord ==
    [kind : {"intent"}, owner : Thread, flagValue : BOOLEAN] \cup
    [kind : {"victim"}, victimValue : Thread]

Other(p) == CHOOSE q \in Thread : q # p

TypeOK ==
    /\ phase \in [Thread -> Phase]
    /\ memoryIntent \in [Thread -> BOOLEAN]
    /\ memoryVictim \in MaybeThread
    /\ buffer \in [Thread -> Seq(WriteRecord)]
    /\ seenIntent \in [Thread -> BOOLEAN]
    /\ seenVictim \in [Thread -> MaybeThread]
    /\ attempts \in [Thread -> 0..MaxRound]
    /\ completed \in [Thread -> 0..MaxRound]

CounterBalance ==
    \A p \in Thread :
      /\ completed[p] <= attempts[p]
      /\ attempts[p] <= completed[p] + 1
      /\ (phase[p] = "outside") <=> (attempts[p] = completed[p])

MutualExclusion ==
    Cardinality({p \in Thread : phase[p] = "critical"}) <= 1

BufferBound == \A p \in Thread : Len(buffer[p]) <= 3

Safety == CounterBalance /\ MutualExclusion /\ BufferBound
StateConstraint == BufferBound

Init ==
    /\ phase = [p \in Thread |-> "outside"]
    /\ memoryIntent = [p \in Thread |-> FALSE]
    /\ memoryVictim = None
    /\ buffer = [p \in Thread |-> <<>>]
    /\ seenIntent = [p \in Thread |-> FALSE]
    /\ seenVictim = [p \in Thread |-> None]
    /\ attempts = [p \in Thread |-> 0]
    /\ completed = [p \in Thread |-> 0]

Begin(p) ==
    /\ p \in Thread
    /\ phase[p] = "outside"
    /\ attempts[p] < MaxRound
    /\ phase' = [phase EXCEPT ![p] = "storeIntent"]
    /\ attempts' = [attempts EXCEPT ![p] = @ + 1]
    /\ UNCHANGED <<memoryIntent, memoryVictim, buffer,
                   seenIntent, seenVictim, completed>>

BufferIntent(p) ==
    /\ p \in Thread
    /\ phase[p] = "storeIntent"
    /\ Len(buffer[p]) < 3
    /\ buffer' = [buffer EXCEPT
         ![p] = Append(@, IntentRecord(p, TRUE))]
    /\ phase' = [phase EXCEPT ![p] = "storeVictim"]
    /\ UNCHANGED <<memoryIntent, memoryVictim,
                   seenIntent, seenVictim, attempts, completed>>

BufferVictim(p) ==
    /\ p \in Thread
    /\ phase[p] = "storeVictim"
    /\ Len(buffer[p]) < 3
    /\ buffer' = [buffer EXCEPT ![p] = Append(@, VictimRecord(p))]
    /\ phase' = [phase EXCEPT ![p] = "fence"]
    /\ UNCHANGED <<memoryIntent, memoryVictim,
                   seenIntent, seenVictim, attempts, completed>>

Flush(p) ==
    /\ p \in Thread
    /\ buffer[p] # <<>>
    /\ LET write == Head(buffer[p])
       IN /\ buffer' = [buffer EXCEPT ![p] = Tail(@)]
          /\ IF write.kind = "intent"
                THEN /\ memoryIntent' =
                           [memoryIntent EXCEPT
                              ![write.owner] = write.flagValue]
                     /\ UNCHANGED memoryVictim
                ELSE /\ memoryVictim' = write.victimValue
                     /\ UNCHANGED memoryIntent
    /\ UNCHANGED <<phase, seenIntent, seenVictim, attempts, completed>>

PassFence(p) ==
    /\ p \in Thread
    /\ phase[p] = "fence"
    /\ buffer[p] = <<>>
    /\ phase' = [phase EXCEPT ![p] = "readIntent"]
    /\ UNCHANGED <<memoryIntent, memoryVictim, buffer,
                   seenIntent, seenVictim, attempts, completed>>

ReadIntent(p) ==
    /\ p \in Thread
    /\ phase[p] = "readIntent"
    /\ seenIntent' = [seenIntent EXCEPT ![p] = memoryIntent[Other(p)]]
    /\ phase' = [phase EXCEPT ![p] = "readVictim"]
    /\ UNCHANGED <<memoryIntent, memoryVictim, buffer,
                   seenVictim, attempts, completed>>

ReadVictim(p) ==
    /\ p \in Thread
    /\ phase[p] = "readVictim"
    /\ seenVictim' = [seenVictim EXCEPT ![p] = memoryVictim]
    /\ phase' = [phase EXCEPT ![p] = "check"]
    /\ UNCHANGED <<memoryIntent, memoryVictim, buffer,
                   seenIntent, attempts, completed>>

TryEnter(p) ==
    /\ p \in Thread
    /\ phase[p] = "check"
    /\ phase' = [phase EXCEPT
         ![p] = IF ~seenIntent[p] \/ seenVictim[p] # p
                   THEN "critical"
                   ELSE "readIntent"]
    /\ UNCHANGED <<memoryIntent, memoryVictim, buffer,
                   seenIntent, seenVictim, attempts, completed>>

ExitCritical(p) ==
    /\ p \in Thread
    /\ phase[p] = "critical"
    /\ Len(buffer[p]) < 3
    /\ buffer' = [buffer EXCEPT
         ![p] = Append(@, IntentRecord(p, FALSE))]
    /\ phase' = [phase EXCEPT ![p] = "outside"]
    /\ completed' = [completed EXCEPT ![p] = @ + 1]
    /\ UNCHANGED <<memoryIntent, memoryVictim,
                   seenIntent, seenVictim, attempts>>

ProgramStep(p) ==
    Begin(p) \/ BufferIntent(p) \/ BufferVictim(p) \/ PassFence(p) \/
    ReadIntent(p) \/ ReadVictim(p) \/ TryEnter(p) \/ ExitCritical(p)

Next ==
    \/ \E p \in Thread : ProgramStep(p)
    \/ \E p \in Thread : Flush(p)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A p \in Thread : WF_vars(ProgramStep(p))
    /\ \A p \in Thread : SF_vars(Flush(p))

Liveness == <>(\A p \in Thread : completed[p] = MaxRound)

=============================================================================
