# Quota-gap replacement search

This search applied [SOURCE-ADMISSION.md](SOURCE-ADMISSION.md) without writing
new specifications or configurations. The machine-readable record is
[`registry/quota-gap-replacement-audit-v1.yaml`](../registry/quota-gap-replacement-audit-v1.yaml).

## Result

No candidate is ready to enter the scored slate in this audit.

- **Dual writes with vector clocks** is static-qualified for a clock/causality
  slot. Its pinned PlusCal model, finite config, MIT license, prose, temporal
  property, and pinned `Json.tla` dependency are complete. Fresh SANY passed.
  Its category is not perfect because the application is also a consistency
  race.
- **TCP connection establishment** already has a fresh exhaustive TLC pass:
  6,322 generated states, 1,182 distinct states, depth 14, and 0.81 seconds.
  It can fill the coordination slot only if connection lifecycle is accepted
  in that category.
- **CSP stack-pool reclamation** is static-qualified for memory reclamation.
  It has an Apache-2.0 license, a finite committed config, four configured
  safety properties, detailed design prose, and a fresh SANY pass. It is a
  recent source and still needs an unrestricted TLC run.

The local managed sandbox prevented TLC worker startup because this TLC build
opens a local listener. That environment failure is not recorded as a source
failure.

## Important rejections

- The official **Huang termination-detection** source passes SANY, but its
  committed `ALIAS` config is not executable with the benchmark's TLC 2.19.
- **MongoDB replica-set reconfiguration** has an explicit CC BY notice in the
  protocol file, but the exact model-checking wrapper has no file notice. The
  strict license check therefore fails closed.
- The archived **hybrid logical clock** artifact still lacks a complete source
  license notice.
- **ONOS SDRAN topology** has no committed finite TLC config.

## Remaining gap

One of the two election/membership/clocks/snapshots/termination slots still has
no strict source-ready candidate. The scored slate should stay unchanged until
the two static-qualified configs finish TLC and the TCP category decision is
made.
