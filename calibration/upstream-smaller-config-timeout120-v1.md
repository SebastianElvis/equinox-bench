# Audited 120-second retries for exact upstream smaller configurations

The two SANY-clean 60-second timeouts in the
[smaller-configuration audit](./upstream-smaller-config-timeouts-v1.md) were
retried under the explicit 120-second per-direction policy. The frozen
60-second reports are the eligibility inputs, so these retries preserve the
same pinned source, exact upstream configuration, declared state vector, and
audited binding mode.

Results:

- `practical-smr-multipaxos` passed both directions with 6,478,046 generated
  states, 2,062,561 distinct states, and maximum depth 28. The directions took
  95.82 and 96.39 seconds. This exact upstream small profile is eligible for
  semantic-gold promotion.
- `snapshot-isolation-key-value-store` remained a SANY-clean timeout in both
  directions at 120 seconds. It remains diagnostic-only and is not eligible
  for promotion under the bounded-contract runtime policy.

No benchmark-authored finite assignment was introduced. The reports continue
to preserve `official_pass = null`; they establish oracle identity only.
