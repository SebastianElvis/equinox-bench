-------------------------------- MODULE TSO --------------------------------
EXTENDS Sequences

IntentWrite(threads) ==
    [kind : {"intent"}, owner : threads, flagValue : BOOLEAN]

VictimWrite(threads) ==
    [kind : {"victim"}, victimValue : threads]

Write(threads) == IntentWrite(threads) \cup VictimWrite(threads)

IntentRecord(p, value) ==
    [kind |-> "intent", owner |-> p, flagValue |-> value]

VictimRecord(p) ==
    [kind |-> "victim", victimValue |-> p]

=============================================================================
