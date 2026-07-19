------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TSO

CONSTANTS Thread, None, MaxRound

ASSUME /\ Cardinality(Thread) = 2
       /\ None \notin Thread
       /\ MaxRound \in Nat \ {0}

Phase ==
    {"outside", "storeIntent", "storeVictim", "fence",
     "readIntent", "readVictim", "check", "critical"}
MaybeThread == Thread \cup {None}
WriteRecord ==
    [kind : {"intent"}, owner : Thread, flagValue : BOOLEAN] \cup
    [kind : {"victim"}, victimValue : Thread]
Other(p) == CHOOSE q \in Thread : q # p

Programmers == {<<"program", p>> : p \in Thread}
Flushers == {<<"flush", p>> : p \in Thread}

(* --algorithm BufferedPeterson {
variables phase = [p \in Thread |-> "outside"],
          memoryIntent = [p \in Thread |-> FALSE],
          memoryVictim = None,
          buffer = [p \in Thread |-> <<>>],
          seenIntent = [p \in Thread |-> FALSE],
          seenVictim = [p \in Thread |-> None],
          attempts = [p \in Thread |-> 0],
          completed = [p \in Thread |-> 0];

fair process (Programmer \in Programmers) {
ProgramLoop:
  while (TRUE) {
    either {
      await phase[self[2]] = "outside"
            /\ attempts[self[2]] < MaxRound;
      phase[self[2]] := "storeIntent";
      attempts[self[2]] := attempts[self[2]] + 1;
    } or {
      await phase[self[2]] = "storeIntent"
            /\ Len(buffer[self[2]]) < 3;
      buffer[self[2]] :=
        Append(buffer[self[2]], IntentRecord(self[2], TRUE));
      phase[self[2]] := "storeVictim";
    } or {
      await phase[self[2]] = "storeVictim"
            /\ Len(buffer[self[2]]) < 3;
      buffer[self[2]] :=
        Append(buffer[self[2]], VictimRecord(self[2]));
      phase[self[2]] := "fence";
    } or {
      await phase[self[2]] = "fence"
            /\ buffer[self[2]] = <<>>;
      phase[self[2]] := "readIntent";
    } or {
      await phase[self[2]] = "readIntent";
      seenIntent[self[2]] := memoryIntent[Other(self[2])];
      phase[self[2]] := "readVictim";
    } or {
      await phase[self[2]] = "readVictim";
      seenVictim[self[2]] := memoryVictim;
      phase[self[2]] := "check";
    } or {
      await phase[self[2]] = "check";
      if (~seenIntent[self[2]]
          \/ seenVictim[self[2]] # self[2]) {
        phase[self[2]] := "critical";
      } else {
        phase[self[2]] := "readIntent";
      };
    } or {
      await phase[self[2]] = "critical"
            /\ Len(buffer[self[2]]) < 3;
      buffer[self[2]] :=
        Append(buffer[self[2]], IntentRecord(self[2], FALSE));
      phase[self[2]] := "outside";
      completed[self[2]] := completed[self[2]] + 1;
    };
  };
}

fair+ process (Flusher \in Flushers) {
FlushLoop:
  while (TRUE) {
    await buffer[self[2]] # <<>>;
    with (write = Head(buffer[self[2]])) {
      buffer[self[2]] := Tail(buffer[self[2]]);
      if (write.kind = "intent") {
        memoryIntent[write.owner] := write.flagValue;
      } else {
        memoryVictim := write.victimValue;
      };
    };
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES phase, memoryIntent, memoryVictim, buffer, seenIntent, seenVictim, 
          attempts, completed

vars == << phase, memoryIntent, memoryVictim, buffer, seenIntent, seenVictim, 
           attempts, completed >>

ProcSet == (Programmers) \cup (Flushers)

Init == (* Global variables *)
        /\ phase = [p \in Thread |-> "outside"]
        /\ memoryIntent = [p \in Thread |-> FALSE]
        /\ memoryVictim = None
        /\ buffer = [p \in Thread |-> <<>>]
        /\ seenIntent = [p \in Thread |-> FALSE]
        /\ seenVictim = [p \in Thread |-> None]
        /\ attempts = [p \in Thread |-> 0]
        /\ completed = [p \in Thread |-> 0]

Programmer(self) == /\ \/ /\ phase[self[2]] = "outside"
                             /\ attempts[self[2]] < MaxRound
                          /\ phase' = [phase EXCEPT ![self[2]] = "storeIntent"]
                          /\ attempts' = [attempts EXCEPT ![self[2]] = attempts[self[2]] + 1]
                          /\ UNCHANGED <<buffer, seenIntent, seenVictim, completed>>
                       \/ /\ phase[self[2]] = "storeIntent"
                             /\ Len(buffer[self[2]]) < 3
                          /\ buffer' = [buffer EXCEPT ![self[2]] = Append(buffer[self[2]], IntentRecord(self[2], TRUE))]
                          /\ phase' = [phase EXCEPT ![self[2]] = "storeVictim"]
                          /\ UNCHANGED <<seenIntent, seenVictim, attempts, completed>>
                       \/ /\ phase[self[2]] = "storeVictim"
                             /\ Len(buffer[self[2]]) < 3
                          /\ buffer' = [buffer EXCEPT ![self[2]] = Append(buffer[self[2]], VictimRecord(self[2]))]
                          /\ phase' = [phase EXCEPT ![self[2]] = "fence"]
                          /\ UNCHANGED <<seenIntent, seenVictim, attempts, completed>>
                       \/ /\ phase[self[2]] = "fence"
                             /\ buffer[self[2]] = <<>>
                          /\ phase' = [phase EXCEPT ![self[2]] = "readIntent"]
                          /\ UNCHANGED <<buffer, seenIntent, seenVictim, attempts, completed>>
                       \/ /\ phase[self[2]] = "readIntent"
                          /\ seenIntent' = [seenIntent EXCEPT ![self[2]] = memoryIntent[Other(self[2])]]
                          /\ phase' = [phase EXCEPT ![self[2]] = "readVictim"]
                          /\ UNCHANGED <<buffer, seenVictim, attempts, completed>>
                       \/ /\ phase[self[2]] = "readVictim"
                          /\ seenVictim' = [seenVictim EXCEPT ![self[2]] = memoryVictim]
                          /\ phase' = [phase EXCEPT ![self[2]] = "check"]
                          /\ UNCHANGED <<buffer, seenIntent, attempts, completed>>
                       \/ /\ phase[self[2]] = "check"
                          /\ IF ~seenIntent[self[2]]
                                \/ seenVictim[self[2]] # self[2]
                                THEN /\ phase' = [phase EXCEPT ![self[2]] = "critical"]
                                ELSE /\ phase' = [phase EXCEPT ![self[2]] = "readIntent"]
                          /\ UNCHANGED <<buffer, seenIntent, seenVictim, attempts, completed>>
                       \/ /\ phase[self[2]] = "critical"
                             /\ Len(buffer[self[2]]) < 3
                          /\ buffer' = [buffer EXCEPT ![self[2]] = Append(buffer[self[2]], IntentRecord(self[2], FALSE))]
                          /\ phase' = [phase EXCEPT ![self[2]] = "outside"]
                          /\ completed' = [completed EXCEPT ![self[2]] = completed[self[2]] + 1]
                          /\ UNCHANGED <<seenIntent, seenVictim, attempts>>
                    /\ UNCHANGED << memoryIntent, memoryVictim >>

Flusher(self) == /\ buffer[self[2]] # <<>>
                 /\ LET write == Head(buffer[self[2]]) IN
                      /\ buffer' = [buffer EXCEPT ![self[2]] = Tail(buffer[self[2]])]
                      /\ IF write.kind = "intent"
                            THEN /\ memoryIntent' = [memoryIntent EXCEPT ![write.owner] = write.flagValue]
                                 /\ UNCHANGED memoryVictim
                            ELSE /\ memoryVictim' = write.victimValue
                                 /\ UNCHANGED memoryIntent
                 /\ UNCHANGED << phase, seenIntent, seenVictim, attempts, 
                                 completed >>

Next == (\E self \in Programmers: Programmer(self))
           \/ (\E self \in Flushers: Flusher(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Programmers : WF_vars(Programmer(self))
        /\ \A self \in Flushers : SF_vars(Flusher(self))

\* END TRANSLATION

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

Liveness == <>(\A p \in Thread : completed[p] = MaxRound)

=============================================================================
