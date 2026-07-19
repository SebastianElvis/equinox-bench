# Byzantine broadcast machine audit

Status: `machine_audited_pending_independent_expert_review`.

## Frozen artifacts

- Evaluated task digest:
  `sha256:bc6b9a0127d92f42f22add3e0d8ca07a4a9763b3644cde2a381deeb465316ed1`
- Direct golden submission:
  `sha256:bb96061b1d58474672ff4440618b05a63b9a1af7d873eda21354d0bd76b0d22c`
- PlusCal golden submission:
  `sha256:a7fcd0872a786894a095e7a1aab2929147cf553cc4fb011e7226204f87ca7617`
- Trace basis: 20 positive and 20 negative traces, 40/40 machine
  validated.
- Mutants: 12/12 independently executable mutants killed; mutation kill
  rate 1.0.
- Fairness/lasso cases: four, covering full correct-action fairness, no
  fairness, omitted correct-message receipt fairness, and omitted delivery
  fairness.

## Golden scores

Both the direct TLA+ oracle and the independently translated PlusCal golden
pass all ten mandatory gates in the networkless pinned container. The complete
results are:

- `golden-oracle-final-docker-score.json`
- `golden-pluscal-final-docker-score.json`

The hidden evaluator API audit passes across `Check.tla` and all eleven private
configurations.

## Mutant classes

The retained suite distinguishes:

- partial and repeated transmitter broadcast;
- faulty execution of a correct echo action;
- weak and strict relay thresholds;
- forged correct echoes and suppressed Byzantine equivocation;
- duplicate receipt;
- weak and strict delivery thresholds; and
- missing correct-receipt or local-delivery fairness.

Each result was regenerated against the public task digest above. See
`audit.json` for failed gates and submission/result digests.

