----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets, Naturals, Sequences

CONSTANT Actor
ASSUME Actor # {}

Mode == {"read", "write"}
Request == Mode \X Actor

VARIABLES readers, writers, waiting
vars == <<readers, writers, waiting>>

Queued(mode) ==
    {waiting[i][2] :
       i \in {j \in DOMAIN waiting : waiting[j][1] = mode}}

Init == /\ readers = {} /\ writers = {} /\ waiting = <<>>

RequestRead(a) ==
    /\ a \in Actor
    /\ a \notin Queued("read")
    /\ waiting' = Append(waiting, <<"read", a>>)
    /\ UNCHANGED <<readers, writers>>

RequestWrite(a) ==
    /\ a \in Actor
    /\ a \notin Queued("write")
    /\ waiting' = Append(waiting, <<"write", a>>)
    /\ UNCHANGED <<readers, writers>>

Admit ==
    /\ waiting # <<>> /\ writers = {}
    /\ LET request == Head(waiting)
           mode == request[1]
           actor == request[2]
       IN /\ mode \in {"read", "write"}
          /\ (mode = "read" => readers = {})
          /\ IF mode = "read"
                THEN /\ readers' = readers \cup {actor}
                     /\ UNCHANGED writers
                ELSE /\ readers = {}
                     /\ writers' = writers \cup {actor}
                     /\ UNCHANGED readers
    /\ waiting' = Tail(waiting)

Finish(a) ==
    /\ a \in readers \cup writers
    /\ IF a \in readers
          THEN /\ readers' = readers \ {a}
               /\ UNCHANGED writers
          ELSE /\ writers' = writers \ {a}
               /\ UNCHANGED readers
    /\ UNCHANGED waiting

Next ==
    \/ \E a \in Actor : RequestRead(a) \/ RequestWrite(a) \/ Finish(a)
    \/ Admit

Fairness ==
    /\ \A a \in Actor : WF_vars(RequestRead(a)) /\ WF_vars(RequestWrite(a))
    /\ WF_vars(Admit)
    /\ \A a \in Actor : WF_vars(Finish(a))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ readers \subseteq Actor /\ writers \subseteq Actor
    /\ waiting \in Seq(Request)

Safety ==
    /\ TypeOK
    /\ ~(readers # {} /\ writers # {})
    /\ Cardinality(writers) <= 1

Liveness ==
    /\ \A a \in Actor : []<>(a \in readers) /\ []<>(a \notin readers)
    /\ \A a \in Actor : []<>(a \in writers) /\ []<>(a \notin writers)

=============================================================================
