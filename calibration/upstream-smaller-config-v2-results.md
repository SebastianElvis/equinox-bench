# Configured upstream smaller-scope probes v2

The focused v2 audit tested two additional finite-scope reductions copied from
immutable upstream artifacts. Both retain the same root transition module and
configured transition entrypoint as the original timed-out profile.

- PingCAP Distributed Transaction uses upstream
  [`Test3.cfg`](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/Test3.cfg)
  and its stateless
  [`Test3.tla`](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/DistributedTransaction/Test3.tla)
  scope wrapper. It preserves two keys and both transaction modes while
  reducing clients from three to two. The identity probe passed in both
  directions with 17,691 generated states, 1,722 distinct states, and depth
  22.
- Disruptor MPMC uses upstream
  [`Disruptor_MPMC_liveliness.cfg`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/Disruptor/Disruptor_MPMC_liveliness.cfg).
  It preserves two writers, ring size four, and publication bound ten while
  reducing readers from three to two. It remained a SANY-clean bidirectional
  timeout at the normal 60-second limit and is eligible for the audited
  120-second retry.

The additional liveness property in the Disruptor configuration is not used to
define the semantic identity transition relation; both profiles configure the
same `Spec`. No benchmark-authored finite assignment was introduced, and both
reports preserve `official_pass = null`.
