------------------------------ MODULE Solution ------------------------------
EXTENDS Integers

CONSTANT N

Worker == 0..(N - 1)
Color == {"white", "black"}

Passers == {<<"pass", i>> : i \in Worker \ {0}}
Senders == {<<"send", i, j>> : i \in Worker, j \in Worker}
Receivers == {<<"receive", i>> : i \in Worker}
Deactivators == {<<"deactivate", i>> : i \in Worker}

(*
--algorithm RingCreditTermination {
variables active \in [Worker -> BOOLEAN],
          color \in [Worker -> Color],
          counter = [i \in Worker |-> 0],
          pending = [i \in Worker |-> 0],
          tokenPos = 0,
          tokenSum = 0,
          tokenColor = "black";

fair process (System = "system") {
SystemStep:
  while (TRUE) {
    either {
      await tokenPos = 0 /\
            (tokenColor = "black" \/ color[0] = "black" \/
             counter[0] + tokenSum > 0);
      tokenPos := N - 1;
      tokenSum := 0;
      tokenColor := "white";
      color[0] := "white";
    } or {
      with (i \in Worker \ {0}) {
        await tokenPos = i /\ ~active[i];
        tokenPos := i - 1;
        tokenSum := tokenSum + counter[i];
        tokenColor := IF color[i] = "black" THEN "black" ELSE tokenColor;
        color[i] := "white";
      };
    };
  };
}

process (Sender \in Senders) {
SendStep:
  while (TRUE) {
    await self[2] # self[3] /\ active[self[2]];
    counter[self[2]] := counter[self[2]] + 1;
    pending[self[3]] := pending[self[3]] + 1;
  };
}

process (Receiver \in Receivers) {
ReceiveStep:
  while (TRUE) {
    await pending[self[2]] > 0;
    active[self[2]] := TRUE;
    color[self[2]] := "black";
    counter[self[2]] := counter[self[2]] - 1;
    pending[self[2]] := pending[self[2]] - 1;
  };
}

process (Deactivator \in Deactivators) {
DeactivateStep:
  while (TRUE) {
    await active[self[2]];
    active[self[2]] := FALSE;
  };
}
}
*)

\* BEGIN TRANSLATION (chksum(pcal) = "d0bc8b1a" /\ chksum(tla) = "e45a6ab6")
VARIABLES active, color, counter, pending, tokenPos, tokenSum, tokenColor

vars == << active, color, counter, pending, tokenPos, tokenSum, tokenColor >>

ProcSet == {"system"} \cup (Senders) \cup (Receivers) \cup (Deactivators)

Init == (* Global variables *)
        /\ active \in [Worker -> BOOLEAN]
        /\ color \in [Worker -> Color]
        /\ counter = [i \in Worker |-> 0]
        /\ pending = [i \in Worker |-> 0]
        /\ tokenPos = 0
        /\ tokenSum = 0
        /\ tokenColor = "black"

System == /\ \/ /\ tokenPos = 0 /\
                   (tokenColor = "black" \/ color[0] = "black" \/
                    counter[0] + tokenSum > 0)
                /\ tokenPos' = N - 1
                /\ tokenSum' = 0
                /\ tokenColor' = "white"
                /\ color' = [color EXCEPT ![0] = "white"]
             \/ /\ \E i \in Worker \ {0}:
                     /\ tokenPos = i /\ ~active[i]
                     /\ tokenPos' = i - 1
                     /\ tokenSum' = tokenSum + counter[i]
                     /\ tokenColor' = (IF color[i] = "black" THEN "black" ELSE tokenColor)
                     /\ color' = [color EXCEPT ![i] = "white"]
          /\ UNCHANGED << active, counter, pending >>

Sender(self) == /\ self[2] # self[3] /\ active[self[2]]
                /\ counter' = [counter EXCEPT ![self[2]] = counter[self[2]] + 1]
                /\ pending' = [pending EXCEPT ![self[3]] = pending[self[3]] + 1]
                /\ UNCHANGED << active, color, tokenPos, tokenSum, tokenColor >>

Receiver(self) == /\ pending[self[2]] > 0
                  /\ active' = [active EXCEPT ![self[2]] = TRUE]
                  /\ color' = [color EXCEPT ![self[2]] = "black"]
                  /\ counter' = [counter EXCEPT ![self[2]] = counter[self[2]] - 1]
                  /\ pending' = [pending EXCEPT ![self[2]] = pending[self[2]] - 1]
                  /\ UNCHANGED << tokenPos, tokenSum, tokenColor >>

Deactivator(self) == /\ active[self[2]]
                     /\ active' = [active EXCEPT ![self[2]] = FALSE]
                     /\ UNCHANGED << color, counter, pending, tokenPos,
                                     tokenSum, tokenColor >>

Next == System
           \/ (\E self \in Senders: Sender(self))
           \/ (\E self \in Receivers: Receiver(self))
           \/ (\E self \in Deactivators: Deactivator(self))

Spec == /\ Init /\ [][Next]_vars
        /\ WF_vars(System)

\* END TRANSLATION

\* The pinned PlusCal translator refreshes the generated TLA+ above.

\* Exact observable-action wrappers, enabled after translation defines
\* System, Sender, Receiver, and Deactivator.
StartRound ==
    /\ tokenPos = 0
    /\ (tokenColor = "black" \/ color[0] = "black" \/
        counter[0] + tokenSum > 0)
    /\ tokenPos' = N - 1
    /\ tokenSum' = 0
    /\ tokenColor' = "white"
    /\ color' = [color EXCEPT ![0] = "white"]
    /\ UNCHANGED <<active, counter, pending>>

PassToken(i) ==
    /\ i \in Worker \ {0}
    /\ tokenPos = i
    /\ ~active[i]
    /\ tokenPos' = i - 1
    /\ tokenSum' = tokenSum + counter[i]
    /\ tokenColor' =
         IF color[i] = "black" THEN "black" ELSE tokenColor
    /\ color' = [color EXCEPT ![i] = "white"]
    /\ UNCHANGED <<active, counter, pending>>

Send(i, j) ==
    /\ i \in Worker
    /\ j \in Worker \ {i}
    /\ Sender(<<"send", i, j>>)

Receive(i) ==
    /\ i \in Worker
    /\ Receiver(<<"receive", i>>)

Deactivate(i) ==
    /\ i \in Worker
    /\ Deactivator(<<"deactivate", i>>)

TypeOK ==
    /\ N \in Nat \ {0}
    /\ active \in [Worker -> BOOLEAN]
    /\ color \in [Worker -> Color]
    /\ counter \in [Worker -> Int]
    /\ pending \in [Worker -> Nat]
    /\ tokenPos \in Worker
    /\ tokenSum \in Int
    /\ tokenColor \in Color

RECURSIVE SumPending(_)
SumPending(i) == IF i < 0 THEN 0 ELSE pending[i] + SumPending(i - 1)

Terminated == (\A i \in Worker : ~active[i]) /\ SumPending(N - 1) = 0

Detected ==
    /\ tokenPos = 0
    /\ tokenColor = "white"
    /\ tokenSum + counter[0] = 0
    /\ color[0] = "white"
    /\ ~active[0]

Safety == Detected => Terminated
Liveness == Terminated ~> Detected

StateConstraint ==
    /\ \A i \in Worker : pending[i] <= 1 /\ counter[i] \in -1..1
    /\ tokenSum \in (-N)..N

=============================================================================
