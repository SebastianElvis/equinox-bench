# FIFO readers-writers machine audit

Status: `local_machine_audited_pending_independent_expert_review`.

## Frozen evidence

- Task digest:
  `sha256:a18d33e7148aead6fb5dbd22b95a6a6ae0b5c0fa3134edcd5944b1604036bd59`.
- Oracle SHA-256:
  `78f31a6e2ac7b950533df10cd99cf78a702a2ab0be3327cf049bcef56d1aba1e`.
- Direct TLA+ and genuine executable PlusCal both pass all ten mandatory
  gates and explore 67,004 distinct TLC states across evaluator checks.
- All 44 traces validate: 22 positive and 22 negative.
- All 12 retained mutants are machine-distinguished with no timeout or build
  failure.
- Four fairness cases cover full fairness, no fairness, omitted admission
  fairness, and omitted finish fairness.
- Controlled `Safety == FALSE` and `Liveness == FALSE` submissions fail only
  their corresponding gates.

The PlusCal artifact is durable under retranslating: the translator owns
`Init`, `Next`, and `Spec`, while required public `RequestRead`,
`RequestWrite`, `Admit`, and `Finish` names are aliases outside the generated
region. Exported parameterized actions explicitly reject values outside
`Actor`.

Evidence SHA-256 digests:

- direct final score:
  `83c426a5c7a175b8174a84a3d9143d0eae94626402ee0c9d6dcb3a9ec733c8e7`;
- genuine PlusCal final score:
  `1ca7a590f631fd89366c147d1d20b6b6ee0f6d288975c6f6886a91c330961356`;
- trace audit:
  `661fac952f35ef46877b48baf522793071a51882677deca06d3d8c8188d37fd0`;
- mutant audit:
  `35bc351f66bfb03872975219218fbe48b9b91dc208dc89b7ab8a525bb541efa2`;
- fairness audit:
  `5265a53e72e832ee0adb0accaa6f14e724ddf654311ba99eae27e1d3a11a9502`;
  and
- property counterfactual audit:
  `28d5d867c15a33308533e1d86f5e3bb8a656990f440f973cf52c9e301258ec13`.

Independent Expert B review has not been performed and is not claimed.
