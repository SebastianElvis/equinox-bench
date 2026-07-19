# Paper analysis: authenticated Byzantine broadcast

## Model and assumptions

Srikanth and Toueg consider a complete message-passing system with arbitrary
process failures and no digital signatures. Point-to-point communication
identifies the immediate sender, so a Byzantine process can send inconsistent
messages under its own identity but cannot impersonate another process. The
broadcast primitive tolerates `t` Byzantine processes when `n > 3t`.

The public benchmark uses an asynchronous one-message instance. It models the
transmitter's initial send separately from the authenticated echo phase and
tracks identities explicitly rather than using aggregate counters.

## Algorithmic core

For one transmitted value:

- reception of the transmitter's initial value causes a correct process to
  echo;
- reception of echoes from at least `n-2t` distinct identities causes a
  correct process that has not echoed to echo;
- reception of echoes from at least `n-t` distinct identities causes
  delivery.

The TLA+ artifact represents the transmitter's initial delivery through local
initial states, represents correct echoes as persistent sent-message records,
and permits arbitrary subsets of Byzantine echo identities at each receive.
The benchmark refactors that initialization into a visible one-shot action so
an NL-to-TLA+ agent must formalize correct-versus-faulty transmitter behavior.

## Results relevant to evaluation

The source identifies three broadcast properties:

1. **Correctness/validity:** a message broadcast by a correct transmitter is
   accepted by every correct process.
2. **Unforgeability:** if no correct process receives an initial value, no
   correct process accepts it.
3. **Relay:** if any correct process accepts, every correct process accepts.

These properties are assumption-sensitive. Unforgeability is safety and needs
no scheduling fairness. Correctness and relay need eventual correct-message
delivery and progress of continuously enabled correct actions. No liveness is
required of Byzantine sends or of a Byzantine transmitter.

## Benchmark discriminators

The most plausible wrong models:

- count messages instead of distinct authenticated identities;
- let a Byzantine identity forge a correct echo;
- use `N-2*T-1`, `N-2*T+1`, `N-T-1`, or `N-T+1`;
- require a correct transmitter to reach only some correct recipients;
- make Byzantine echo delivery fair, accidentally strengthening faulty-sender
  termination;
- omit receipt or final-delivery fairness;
- allow a correct node to echo repeatedly;
- conflate relay with unconditional faulty-sender validity.

Each retained mutant changes one of these semantics and is paired with a
machine-generated distinguishing result.

