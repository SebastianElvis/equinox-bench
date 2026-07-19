# Bosco validation record

## Frozen evaluator identity

- Task digest:
  `sha256:e0d731bc42c97e0f6e42c53742e98f35233bf37cff048d51b3c57309c41b2b78`
- Evaluator image:
  `tla-agent-bench@sha256:e1085480517b37f2d2234795588c2dd288d298f9ea73ec2e5c68085cabc9c462`
- Container network mode: disabled by the benchmark runner
- Evaluator API audit: valid, one wrapper module, 16 private configurations

Both the direct-TLA+ oracle and the independently authored PlusCal submission
passed all ten mandatory gates locally and in the exact image above. The
PlusCal result includes translation by the pinned translator before scoring.
Both modes produced the same frozen task digest.

The public observable schema is self-contained. It publishes the exact
correct-process function domains, exact `sender`/`value` vote-record fields
and their types, all four quoted phase strings, and the fact that `None` is
the supplied TLC model-value constant rather than the string `"None"`.
`API-AUDIT.md` maps every private wrapper construction and projection back to
that public contract.

| Gate | Direct TLA+ | PlusCal |
|---|---:|---:|
| Package/build | pass | pass |
| Execution | pass | pass |
| Non-vacuity | pass | pass |
| Positive inclusion | pass, 22/22 checks | pass, 22/22 checks |
| Negative exclusion | pass, 22/22 checks | pass, 22/22 checks |
| Under-specification | pass | pass |
| Over-specification | pass | pass |
| Safety | pass | pass |
| Liveness/fairness | pass, 7/7 checks | pass, 7/7 checks |
| Robustness | pass, 2/2 checks | pass, 2/2 checks |

## Evidence quality

- Exact projected traces: 42 machine-validated witnesses, split into 21
  positive and 21 negative traces.
- Mutants: 14 retained non-equivalent mutants, all machine-killed; recorded
  kill rate is 1.0.
- Mutant source audit: all 14 pass an exact-delta check. Replacing each
  declared mutant fragment with its oracle fragment recovers the oracle byte
  for byte. The transition audit also confirms that no mutation's intended
  effect is merely an idempotent set-union stutter.
- Fairness/lasso cases: seven, comprising three positive fairness
  configurations and four expected counterexamples with required fairness
  removed.
- Action non-vacuity explicitly covers sending, receipt, early decision,
  fallback, Byzantine equivocation, and the even-parity fallback case.

The mutation set covers threshold weakening and strengthening, response
identity miscounting, Byzantine equivocation/forgery mistakes, incorrect
fallback values or priority, arbitrary correct votes, and missing send,
delivery, or completion fairness.

## Finite-scope execution

The three scopes are semantically distinct rather than simple size increases:

| Scope | Model purpose | Distinct states | Generated states | Local time | Container time |
|---|---|---:|---:|---:|---:|
| small | Four nodes, one Byzantine node, optimal-resilience behavior | 89,038 | 627,442 | 12.708 s | 14.820 s |
| medium | Five failure-free nodes, four-response even-parity split | 10,274 | 170,220 | 7.080 s | 7.542 s |
| edge | Singleton, fault-free one-step completion with liveness | 8 | 8 | 1.316 s | 0.821 s |

These are exhaustive TLC results from the direct oracle's execution gate.
The private success configurations use only fault-preserving process
symmetries, so a permutation cannot map a correct identity to a Byzantine
identity.

## Source-faithfulness boundary

The task models Bosco's VOTE front end, not the unspecified underlying
consensus protocol. Accordingly, liveness means termination of the front end
under weak fairness for correct sends, correct-to-correct delivery, and
enabled local completion. It does not claim deterministic end-to-end
termination in the fully asynchronous Byzantine model.

The primary paper retains the local estimate whenever there is not exactly
one value above the fallback threshold. The official example omits the
possible even-parity, zero-qualifier branch. The benchmark follows the paper
and includes a dedicated reachable medium-scope witness for that branch. The
source audit records this choice explicitly.

## Reproducibility digests

- Direct-TLA+ local score:
  `sha256:231ff5cfbf2d8301d698544853a5009a1b7425a8cfe85e7eda8ce4037acf48d3`
- PlusCal local score:
  `sha256:aa2ad71035920ad5e29d191825efcaa86f691f7570e4e70cd2bea19daf797688`
- Direct-TLA+ container score:
  `sha256:fa28e896d91028a98c4a741d0f347fe7d5f7aae7c0571c269cc39ab10d43d9c6`
- PlusCal container score:
  `sha256:70375969a76589528ce125c7abca927ae49abe1f5961e94f09e602b494f75870`
- Trace audit:
  `sha256:08ef35a8d25aa79ea7f0f757a00703195cb14650e46c2bfd8a2e233bc58842dc`
- Mutant audit:
  `sha256:feb34f5719e4b7bd4a7c5b15efc07d90c916bb274ef7f6e48a71b4859a97489d`
- Public/private API audit:
  `sha256:70d1459f4f11d75b9a7384a206be1d58619666249aa6a97823c50926c29d3b94`
- Mutant semantics audit:
  `sha256:ea48ccff3020aa24f6dfb5a61df50a1f1e89d54db33ea676ce25fc501cd05069`
- Executable exact-delta audit:
  `sha256:583f501ba9af4145da9a2cdb7db9835c55add38c141bc082cfe89f297895f7ba`
- DISC 2008 author PDF:
  `sha256:733281d2e801054a3fdbaa9fda864a56a76b5a43a78ad597a21781e09f3f9c97`
- Pinned official TLA+ module:
  `sha256:a2b9f8564b658992f036dadaeb5acdc8ba8b79ba1262400ca3217721796f7fd8`
- Pinned TLA+ Examples MIT license:
  `sha256:9fce60dd2b6c2be72803e96fc67f0a34b91b073ead999cea21d00c33b8bce147`
