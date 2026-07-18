-------------------------------- MODULE TSO --------------------------------
EXTENDS Sequences

CONSTANT Thread

IntentWrite ==
    [kind : {"intent"}, owner : Thread, flagValue : BOOLEAN]

VictimWrite ==
    [kind : {"victim"}, victimValue : Thread]

Write == IntentWrite \cup VictimWrite

IntentRecord(p, value) ==
    [kind |-> "intent", owner |-> p, flagValue |-> value]

VictimRecord(p) ==
    [kind |-> "victim", victimValue |-> p]

=============================================================================
