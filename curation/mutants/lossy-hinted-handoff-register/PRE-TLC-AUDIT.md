# Lossy hinted-handoff register exact-contract refreeze

Status: static preparation complete; executable evidence pending serialized
TLC release.

## Contract repair

Prompt version 1.3 publishes the six exact aliases already present in the
oracle and prose:

- `Clock == [Client -> 0..MaxCounter]`;
- `Version == [value : Value, clock : Clock]`;
- `Hint == [target : Replica, version : Version]`;
- the seven-member quoted `Kind` set;
- the exact seven-field `Message` record;
- the four-member quoted `Phase` set.

All eleven observable variable types are now executable TLA+ expressions.
The prompt explicitly distinguishes quoted phases/message kinds from the
unquoted `NoClient` and `NoReplica` model-value sentinels.

## Candidate properties

Candidate-authored `Liveness` and the exact required fairness are already
executed by `liveness-candidate.cfg` and
`liveness-required-fairness.cfg`. The new `candidate-safety.cfg` executes
candidate-authored `Safety` independently of hidden canonical sibling, hint,
and quorum checks. The existing seven fairness cases are unchanged.

## Frozen source evidence

- Oracle package digest before this task-only repair:
  `sha256:e828e8dfb534ce18289822aa988132e164ddda7b040d94fb571df1e1584236f3`.
- Trace declaration: 21 positive and 22 negative witnesses.
- Mutant declaration: 12 retained mutants.
- Fairness declaration: 7 cases.
- Rationale SHA-256:
  `635a1add4a96895f8eecd72768d2573614325d5adbf11318594cebf0cd1ccec1`.
- Private fact-sheet SHA-256:
  `4f374df724a200a9e1d181f2580ffcdc5785386cf6db50abef0931b463c90be5`.
- Source-audit SHA-256:
  `1237cbf7705bb29e2ed106d98eebef7160420c4cf6fa011bb620d2c9a55e96a4`.

The rationale's version statement is updated to 1.3 while retaining the Dynamo
SOSP paper links, pinned TLA+ Examples and PlusCal artifact revisions, license
boundary, local PDF digest, and the why-selected explanation covering
sloppy-holder accounting, sibling preservation, durable hints, lossy
acknowledgements, and conditional liveness.

## Post-release plan

1. Run evaluator API/SANY validation and freeze the resulting task digest.
2. Score the direct oracle with one TLC worker.
3. Replay all 43 traces and refreeze all 12 retained-mutant witnesses.
4. Run a controlled `Safety == FALSE` submission and require an isolated
   safety-only failure; retain the existing candidate-Liveness and fairness
   diagnostics.
5. Re-audit all seven fairness cases, including clogged-slot service and
   transient quorum loss.
6. Build and translate a genuine PlusCal golden or retain PlusCal parity as an
   explicit release blocker.

No Java, translator, SANY, TLC, API audit, Docker, or executable result is
claimed by this preparation note.
