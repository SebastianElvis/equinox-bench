------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Node, Value, NoValue, MaxEpoch, InitialMembers

(* --algorithm EpochFencedReconfiguration {
variables
  epoch = 0,
  members = InitialMembers,
  phase = "idle",
  pendingEpoch = 0,
  pendingMembers = InitialMembers,
  requested = NoValue,
  proposal = NoValue,
  oldAcks = {},
  newAcks = {},
  up = Node,
  acceptedEpoch = [n \in Node |-> 0],
  acceptedValue = [n \in Node |-> NoValue],
  decided = NoValue;

define {
  IsQuorum(Q, S) ==
      /\ Q \subseteq S
      /\ 2 * Cardinality(Q) > Cardinality(S)

  MaxOf(S) == CHOOSE e \in S : \A f \in S : e >= f

  ResponseEpochs ==
      {acceptedEpoch[n] :
         n \in {m \in oldAcks : acceptedValue[m] # NoValue}}

  HighestResponseValues ==
      IF ResponseEpochs = {}
      THEN {}
      ELSE {acceptedValue[n] :
               n \in {m \in oldAcks :
                        /\ acceptedValue[m] # NoValue
                        /\ acceptedEpoch[m] = MaxOf(ResponseEpochs)}}
}

process (Beginner \in
  {<<"begin", v, newMembers>> :
     v \in Value, newMembers \in SUBSET Node \ {{}}}) {
PCBegin:
  await phase = "idle" /\ epoch < MaxEpoch;
  pendingEpoch := epoch + 1;
  pendingMembers := self[3];
  requested := self[2];
  proposal := NoValue;
  oldAcks := {};
  newAcks := {};
  phase := "preparing";
  goto PCBegin;
}

fair process (Preparer \in {<<"prepare", n>> : n \in Node}) {
PCPrepare:
  await phase = "preparing" /\ self[2] \in members \cap up;
  oldAcks := oldAcks \cup {self[2]};
  goto PCPrepare;
}

fair process (Installer = <<"install">>) {
PCInstall:
  await phase = "preparing" /\ IsQuorum(oldAcks, members);
  proposal :=
    IF HighestResponseValues = {}
    THEN requested
    ELSE CHOOSE v \in HighestResponseValues : TRUE;
  phase := "writing";
  newAcks := {};
  goto PCInstall;
}

fair process (Writer \in {<<"write", n>> : n \in Node}) {
PCWrite:
  await phase = "writing"
        /\ self[2] \in pendingMembers \cap up
        /\ proposal \in Value
        /\ (acceptedEpoch[self[2]] < pendingEpoch
             \/ (acceptedEpoch[self[2]] = pendingEpoch
                  /\ acceptedValue[self[2]] \in {NoValue, proposal}));
  acceptedEpoch[self[2]] := pendingEpoch;
  acceptedValue[self[2]] := proposal;
  newAcks := newAcks \cup {self[2]};
  goto PCWrite;
}

fair process (Committer = <<"commit">>) {
PCCommit:
  await phase = "writing"
        /\ IsQuorum(newAcks, pendingMembers)
        /\ decided \in {NoValue, proposal};
  epoch := pendingEpoch;
  members := pendingMembers;
  decided := proposal;
  phase := "idle";
  goto PCCommit;
}

process (Crasher \in {<<"crash", n>> : n \in Node}) {
PCCrash:
  await self[2] \in up;
  up := up \ {self[2]};
  goto PCCrash;
}

process (Recoverer \in {<<"recover", n>> : n \in Node}) {
PCRecover:
  await self[2] \in Node \ up;
  up := up \cup {self[2]};
  goto PCRecover;
}
}
*)

\* BEGIN TRANSLATION
VARIABLES epoch, members, phase, pendingEpoch, pendingMembers, requested, 
          proposal, oldAcks, newAcks, up, acceptedEpoch, acceptedValue, 
          decided, pc

(* define statement *)
IsQuorum(Q, S) ==
    /\ Q \subseteq S
    /\ 2 * Cardinality(Q) > Cardinality(S)

MaxOf(S) == CHOOSE e \in S : \A f \in S : e >= f

ResponseEpochs ==
    {acceptedEpoch[n] :
       n \in {m \in oldAcks : acceptedValue[m] # NoValue}}

HighestResponseValues ==
    IF ResponseEpochs = {}
    THEN {}
    ELSE {acceptedValue[n] :
             n \in {m \in oldAcks :
                      /\ acceptedValue[m] # NoValue
                      /\ acceptedEpoch[m] = MaxOf(ResponseEpochs)}}


vars == << epoch, members, phase, pendingEpoch, pendingMembers, requested, 
           proposal, oldAcks, newAcks, up, acceptedEpoch, acceptedValue, 
           decided, pc >>

ProcSet == ({<<"begin", v, newMembers>> :
               v \in Value, newMembers \in SUBSET Node \ {{}}}) \cup ({<<"prepare", n>> : n \in Node}) \cup {<<"install">>} \cup ({<<"write", n>> : n \in Node}) \cup {<<"commit">>} \cup ({<<"crash", n>> : n \in Node}) \cup ({<<"recover", n>> : n \in Node})

Init == (* Global variables *)
        /\ epoch = 0
        /\ members = InitialMembers
        /\ phase = "idle"
        /\ pendingEpoch = 0
        /\ pendingMembers = InitialMembers
        /\ requested = NoValue
        /\ proposal = NoValue
        /\ oldAcks = {}
        /\ newAcks = {}
        /\ up = Node
        /\ acceptedEpoch = [n \in Node |-> 0]
        /\ acceptedValue = [n \in Node |-> NoValue]
        /\ decided = NoValue
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"begin", v, newMembers>> :
                                                       v \in Value, newMembers \in SUBSET Node \ {{}}} -> "PCBegin"
                                        [] self \in {<<"prepare", n>> : n \in Node} -> "PCPrepare"
                                        [] self = <<"install">> -> "PCInstall"
                                        [] self \in {<<"write", n>> : n \in Node} -> "PCWrite"
                                        [] self = <<"commit">> -> "PCCommit"
                                        [] self \in {<<"crash", n>> : n \in Node} -> "PCCrash"
                                        [] self \in {<<"recover", n>> : n \in Node} -> "PCRecover"]

PCBegin(self) == /\ pc[self] = "PCBegin"
                 /\ phase = "idle" /\ epoch < MaxEpoch
                 /\ pendingEpoch' = epoch + 1
                 /\ pendingMembers' = self[3]
                 /\ requested' = self[2]
                 /\ proposal' = NoValue
                 /\ oldAcks' = {}
                 /\ newAcks' = {}
                 /\ phase' = "preparing"
                 /\ pc' = [pc EXCEPT ![self] = "PCBegin"]
                 /\ UNCHANGED << epoch, members, up, acceptedEpoch, 
                                 acceptedValue, decided >>

Beginner(self) == PCBegin(self)

PCPrepare(self) == /\ pc[self] = "PCPrepare"
                   /\ phase = "preparing" /\ self[2] \in members \cap up
                   /\ oldAcks' = (oldAcks \cup {self[2]})
                   /\ pc' = [pc EXCEPT ![self] = "PCPrepare"]
                   /\ UNCHANGED << epoch, members, phase, pendingEpoch, 
                                   pendingMembers, requested, proposal, 
                                   newAcks, up, acceptedEpoch, acceptedValue, 
                                   decided >>

Preparer(self) == PCPrepare(self)

PCInstall == /\ pc[<<"install">>] = "PCInstall"
             /\ phase = "preparing" /\ IsQuorum(oldAcks, members)
             /\ proposal' = (IF HighestResponseValues = {}
                             THEN requested
                             ELSE CHOOSE v \in HighestResponseValues : TRUE)
             /\ phase' = "writing"
             /\ newAcks' = {}
             /\ pc' = [pc EXCEPT ![<<"install">>] = "PCInstall"]
             /\ UNCHANGED << epoch, members, pendingEpoch, pendingMembers, 
                             requested, oldAcks, up, acceptedEpoch, 
                             acceptedValue, decided >>

Installer == PCInstall

PCWrite(self) == /\ pc[self] = "PCWrite"
                 /\ phase = "writing"
                    /\ self[2] \in pendingMembers \cap up
                    /\ proposal \in Value
                    /\ (acceptedEpoch[self[2]] < pendingEpoch
                         \/ (acceptedEpoch[self[2]] = pendingEpoch
                              /\ acceptedValue[self[2]] \in {NoValue, proposal}))
                 /\ acceptedEpoch' = [acceptedEpoch EXCEPT ![self[2]] = pendingEpoch]
                 /\ acceptedValue' = [acceptedValue EXCEPT ![self[2]] = proposal]
                 /\ newAcks' = (newAcks \cup {self[2]})
                 /\ pc' = [pc EXCEPT ![self] = "PCWrite"]
                 /\ UNCHANGED << epoch, members, phase, pendingEpoch, 
                                 pendingMembers, requested, proposal, oldAcks, 
                                 up, decided >>

Writer(self) == PCWrite(self)

PCCommit == /\ pc[<<"commit">>] = "PCCommit"
            /\ phase = "writing"
               /\ IsQuorum(newAcks, pendingMembers)
               /\ decided \in {NoValue, proposal}
            /\ epoch' = pendingEpoch
            /\ members' = pendingMembers
            /\ decided' = proposal
            /\ phase' = "idle"
            /\ pc' = [pc EXCEPT ![<<"commit">>] = "PCCommit"]
            /\ UNCHANGED << pendingEpoch, pendingMembers, requested, proposal, 
                            oldAcks, newAcks, up, acceptedEpoch, acceptedValue >>

Committer == PCCommit

PCCrash(self) == /\ pc[self] = "PCCrash"
                 /\ self[2] \in up
                 /\ up' = up \ {self[2]}
                 /\ pc' = [pc EXCEPT ![self] = "PCCrash"]
                 /\ UNCHANGED << epoch, members, phase, pendingEpoch, 
                                 pendingMembers, requested, proposal, oldAcks, 
                                 newAcks, acceptedEpoch, acceptedValue, 
                                 decided >>

Crasher(self) == PCCrash(self)

PCRecover(self) == /\ pc[self] = "PCRecover"
                   /\ self[2] \in Node \ up
                   /\ up' = (up \cup {self[2]})
                   /\ pc' = [pc EXCEPT ![self] = "PCRecover"]
                   /\ UNCHANGED << epoch, members, phase, pendingEpoch, 
                                   pendingMembers, requested, proposal, 
                                   oldAcks, newAcks, acceptedEpoch, 
                                   acceptedValue, decided >>

Recoverer(self) == PCRecover(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == Installer \/ Committer
           \/ (\E self \in {<<"begin", v, newMembers>> :
                              v \in Value, newMembers \in SUBSET Node \ {{}}}: Beginner(self))
           \/ (\E self \in {<<"prepare", n>> : n \in Node}: Preparer(self))
           \/ (\E self \in {<<"write", n>> : n \in Node}: Writer(self))
           \/ (\E self \in {<<"crash", n>> : n \in Node}: Crasher(self))
           \/ (\E self \in {<<"recover", n>> : n \in Node}: Recoverer(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"prepare", n>> : n \in Node} : WF_vars(Preparer(self))
        /\ WF_vars(Installer)
        /\ \A self \in {<<"write", n>> : n \in Node} : WF_vars(Writer(self))
        /\ WF_vars(Committer)

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

\* The exact public action API wraps tagged PlusCal process actions.
Begin(v, newMembers) ==
    /\ v \in Value
    /\ newMembers \in SUBSET Node
    /\ newMembers # {}
    /\ PCBegin(<<"begin", v, newMembers>>)

PrepareAck(n) ==
    /\ n \in Node
    /\ PCPrepare(<<"prepare", n>>)

InstallView == PCInstall

WriteAck(n) ==
    /\ n \in Node
    /\ PCWrite(<<"write", n>>)

Commit == PCCommit

Crash(n) ==
    /\ n \in Node
    /\ PCCrash(<<"crash", n>>)

Recover(n) ==
    /\ n \in Node
    /\ PCRecover(<<"recover", n>>)

TypeOK ==
    /\ Cardinality(Node) >= 3
    /\ Value # {}
    /\ NoValue \notin Value
    /\ NoValue \notin Node
    /\ InitialMembers \in SUBSET Node
    /\ InitialMembers # {}
    /\ MaxEpoch \in Nat
    /\ epoch \in 0..MaxEpoch
    /\ members \in SUBSET Node
    /\ members # {}
    /\ phase \in {"idle", "preparing", "writing"}
    /\ pendingEpoch \in 0..MaxEpoch
    /\ pendingMembers \in SUBSET Node
    /\ pendingMembers # {}
    /\ requested \in Value \cup {NoValue}
    /\ proposal \in Value \cup {NoValue}
    /\ oldAcks \in SUBSET Node
    /\ newAcks \in SUBSET Node
    /\ up \in SUBSET Node
    /\ acceptedEpoch \in [Node -> 0..MaxEpoch]
    /\ acceptedValue \in [Node -> Value \cup {NoValue}]
    /\ decided \in Value \cup {NoValue}

Agreement ==
    /\ \A i, j \in Node :
         /\ acceptedValue[i] # NoValue
         /\ acceptedValue[j] # NoValue
         /\ acceptedEpoch[i] = acceptedEpoch[j]
         => acceptedValue[i] = acceptedValue[j]
    /\ decided # NoValue =>
         \E Q \in SUBSET members :
           /\ IsQuorum(Q, members)
           /\ \A n \in Q : acceptedValue[n] = decided

Safety == TypeOK /\ Agreement

RelevantMembers ==
    IF phase = "preparing" THEN members ELSE pendingMembers

Liveness ==
    \A Q \in SUBSET Node :
      [](/\ phase # "idle"
         /\ <>[](/\ IsQuorum(Q, RelevantMembers)
                  /\ Q \subseteq up)
         => <>(phase = "idle"))

=============================================================================
