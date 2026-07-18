------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Node, Value, NoValue, MaxEpoch, InitialMembers

VARIABLES epoch, members, phase, pendingEpoch, pendingMembers,
          requested, proposal, oldAcks, newAcks, up,
          acceptedEpoch, acceptedValue, decided

Vars == <<epoch, members, phase, pendingEpoch, pendingMembers,
          requested, proposal, oldAcks, newAcks, up,
          acceptedEpoch, acceptedValue, decided>>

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

Init ==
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

Begin(v, newMembers) ==
    /\ phase = "idle"
    /\ epoch < MaxEpoch
    /\ v \in Value
    /\ newMembers \in SUBSET Node
    /\ newMembers # {}
    /\ pendingEpoch' = epoch + 1
    /\ pendingMembers' = newMembers
    /\ requested' = v
    /\ proposal' = NoValue
    /\ oldAcks' = {}
    /\ newAcks' = {}
    /\ phase' = "preparing"
    /\ UNCHANGED <<epoch, members, up, acceptedEpoch, acceptedValue, decided>>

PrepareAck(n) ==
    /\ phase = "preparing"
    /\ n \in members \cap up
    /\ oldAcks' = oldAcks \cup {n}
    /\ UNCHANGED <<epoch, members, phase, pendingEpoch, pendingMembers,
                   requested, proposal, newAcks, up,
                   acceptedEpoch, acceptedValue, decided>>

InstallView ==
    /\ phase = "preparing"
    /\ IsQuorum(oldAcks, members)
    /\ proposal' =
         IF HighestResponseValues = {}
         THEN requested
         ELSE CHOOSE v \in HighestResponseValues : TRUE
    /\ phase' = "writing"
    /\ newAcks' = {}
    /\ UNCHANGED <<epoch, members, pendingEpoch, pendingMembers,
                   requested, oldAcks, up, acceptedEpoch, acceptedValue, decided>>

WriteAck(n) ==
    /\ phase = "writing"
    /\ n \in pendingMembers \cap up
    /\ proposal \in Value
    /\ \/ acceptedEpoch[n] < pendingEpoch
       \/ /\ acceptedEpoch[n] = pendingEpoch
          /\ acceptedValue[n] \in {NoValue, proposal}
    /\ acceptedEpoch' = [acceptedEpoch EXCEPT ![n] = pendingEpoch]
    /\ acceptedValue' = [acceptedValue EXCEPT ![n] = proposal]
    /\ newAcks' = newAcks \cup {n}
    /\ UNCHANGED <<epoch, members, phase, pendingEpoch, pendingMembers,
                   requested, proposal, oldAcks, up, decided>>

Commit ==
    /\ phase = "writing"
    /\ IsQuorum(newAcks, pendingMembers)
    /\ decided \in {NoValue, proposal}
    /\ epoch' = pendingEpoch
    /\ members' = pendingMembers
    /\ decided' = proposal
    /\ phase' = "idle"
    /\ UNCHANGED <<pendingEpoch, pendingMembers, requested, proposal,
                   oldAcks, newAcks, up, acceptedEpoch, acceptedValue>>

Crash(n) ==
    /\ n \in up
    /\ up' = up \ {n}
    /\ acceptedValue' = [acceptedValue EXCEPT ![n] = NoValue]
    /\ UNCHANGED <<epoch, members, phase, pendingEpoch, pendingMembers,
                   requested, proposal, oldAcks, newAcks,
                   acceptedEpoch, decided>>

Recover(n) ==
    /\ n \in Node \ up
    /\ up' = up \cup {n}
    /\ UNCHANGED <<epoch, members, phase, pendingEpoch, pendingMembers,
                   requested, proposal, oldAcks, newAcks,
                   acceptedEpoch, acceptedValue, decided>>

Next ==
    \/ \E v \in Value, newMembers \in SUBSET Node : Begin(v, newMembers)
    \/ \E n \in Node : PrepareAck(n)
    \/ InstallView
    \/ \E n \in Node : WriteAck(n)
    \/ Commit
    \/ \E n \in Node : Crash(n)
    \/ \E n \in Node : Recover(n)

TypeOK ==
    /\ Node # {}
    /\ Value # {}
    /\ NoValue \notin Value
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

Fairness ==
    /\ \A n \in Node : WF_Vars(PrepareAck(n))
    /\ \A n \in Node : WF_Vars(WriteAck(n))
    /\ WF_Vars(InstallView)
    /\ WF_Vars(Commit)

Spec == Init /\ [][Next]_Vars /\ Fairness

Liveness ==
    \A Q \in SUBSET Node :
      [](/\ phase # "idle"
         /\ <>[](/\ IsQuorum(Q, RelevantMembers)
                  /\ Q \subseteq up)
         => <>(phase = "idle"))

=============================================================================
