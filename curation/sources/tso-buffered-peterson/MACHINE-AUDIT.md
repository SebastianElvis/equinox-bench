# TSO-buffered Peterson machine audit

Status: `networkless_docker_verified_pending_independent_expert_review`.

## Frozen local evidence

- Task digest:
  `sha256:dca6c571a7aa307f51b79d084e2172081eeae22a7c199ebb014452b67df4fdc4`.
- Oracle SHA-256:
  `3d1e99eebb63f7a8c5ac5d1549876f0d930808785a4a7f2523ef24377d63f8a9`.
- The direct oracle and a genuine multiprocess PlusCal realization pass all
  ten mandatory gates in the pinned, networkless evaluator image.
- All 40 traces (20 positive and 20 distinct negative) are machine-validated.
- All 12 retained mutants are machine-distinguished (kill rate 1.0): eleven
  by exact targeted trace replay and the omitted-flush-fairness mutant by full
  scoring.
- Four fairness/lasso cases cover full progress, completely unfair
  stuttering, missing flush fairness, and missing program fairness.
- Controlled `Safety == FALSE` and `Liveness == FALSE` submissions fail only
  their corresponding mandatory gate.

The fairness mutant was evaluated at the pre-freeze task digest
`sha256:7607a470f0aaf03d842de9ce87cdc035c42e91944f4fca08340d7c687ba7ff41`.
Stamping the fairness-mutant result hash into the private manifest produced
the frozen digest above without changing protocol semantics or evaluator
configurations. The property counterfactuals were then rerun against the
frozen digest.

Evidence SHA-256 digests:

- trace audit:
  `f39591021bdea7cc1cdc859ece1a585b2ac2af26654005c9a26fc214397413b2`;
- mutant audit:
  `f4d7c378ac0b44f288cd95247e4426c35cd3a8ab241f9ea8075572a7fdd547c7`;
- fairness audit:
  `232717cd02854fd0bf0428c3e450f2b4aeac52537baed14b42a0f9c3ae26aedc`;
- property counterfactual audit:
  `8dea731200378e011138a0cac73ea4a60f47b2baabe0b64f8fc656228177934b`;
- final networkless Docker direct score:
  `6ecd307c57cbaacc7d2680cc699fd5b735440eba5d10bd9ed97c413270e1c56f`;
- final networkless Docker PlusCal score:
  `43cad68983b20cb7ebade91ba955e2a9f2aa163f9d8d9e03edf7c68834ed15a4`.

Both official scores used evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers and no network access. Each explores 17,141 aggregate
distinct states across the evaluator checks.

## Observable API audit

The public contract defines exact `Phase`, `MaybeThread`, and `WriteRecord`
aliases. It publishes the eight quoted phase strings, the two quoted record
kinds, and states that `None` is a supplied model value rather than a string.
Contract lint checks all three aliases and all eight observable variables with
no issues. The evaluator API audit finds 15 private configurations, all using
only the approved `Check.tla` wrapper.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (permuted thread identities, one round) | 737 | 400 |
| small (two threads, one round) | 737 | 400 |
| medium (two threads, two rounds) | 7,027 | 3,260 |

Together the scopes reach all nine required actions. The two-round scope
exercises the distinctive three-record FIFO containing a buffered release
followed by the next acquisition's intent and victim stores.

## Direct/PlusCal equivalence

The PlusCal artifact contains actual fair `Programmer` processes and
strongly fair `Flusher` processes. Translation produces the scored TLA+
relation; it is not a TLA+ model mislabeled as PlusCal. Both realizations pass
the same 40 traces and all safety, liveness, robustness, and property-quality
checks, with 17,141 aggregate distinct TLC states across evaluator checks.

## Mutation and property evidence

The targeted mutants cover an unknown thread, wrong write owner, immediate
intent visibility, wrong victim, LIFO flush, fence bypass, reading one's own
intent, stale victim snapshots, ignored victim snapshots, unconditional
entry, and immediate release visibility. Each has a named distinguishing
trace and unique result digest. Removing strong flush fairness fails the
liveness gate.

Candidate `Safety`, candidate `Liveness`, and an independently stated formula
requiring weak program fairness and strong flush fairness are checked in
dedicated configurations. The controlled false-property submissions confirm
that those checks are semantic rather than parse-only.

## Provenance limitation

This is a newly authored bounded composition, not a transcription. The
[x86-TSO paper](https://www.cl.cam.ac.uk/~pes20/weakmemory/cacm.pdf) and pinned
[Herdtools7 x86 catalogue](https://github.com/herd/herdtools7/tree/d7aeb2e97b410e15029133bc37ce287b7068ca89/catalogue/x86)
supply the weak-memory lineage; the pinned
[TLA+ Examples Peterson model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/locks_auxiliary_vars/Peterson.tla)
supplies the lock lineage. The task models only the FIFO store-buffer and
full-fence fragment needed by this protocol, not complete x86.

## Reproduction

```sh
uv run tlabench validate-task tasks/private/tso-buffered-peterson --private
uv run tlabench lint-contract tasks/private/tso-buffered-peterson
uv run tlabench audit-evaluator-api tasks/private/tso-buffered-peterson
uv run tlabench audit-traces tasks/private/tso-buffered-peterson \
  tasks/private/tso-buffered-peterson/oracle --jar tools/tla2tools.jar \
  --jobs 1 --output \
  curation/mutants/tso-buffered-peterson/trace-audit.json
uv run tlabench score tasks/private/tso-buffered-peterson \
  examples/submissions/tso-buffered-peterson/oracle \
  --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --workers 8 --curation --output \
  curation/mutants/tso-buffered-peterson/direct-final-score.json
uv run tlabench score tasks/private/tso-buffered-peterson \
  examples/submissions/tso-buffered-peterson/pluscal \
  --docker \
  --image tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  --workers 8 --curation --output \
  curation/mutants/tso-buffered-peterson/pluscal-final-score.json
```

Independent Expert B review has not been performed and is not claimed.
