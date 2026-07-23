# Cosmos DB bounded semantic probe

## Result

The Cosmos DB source model passed both bounded behavior checks.

- Oracle behavior accepted by the renamed source: pass
- Renamed-source behavior accepted by the oracle: pass
- States generated in each direction: 70
- Distinct states in each direction: 32
- Search depth in each direction: 10

This is source-against-source calibration evidence. It is not an agent score.

## Evaluator change

The upstream TLC configuration uses module-scoped finite overrides such as:

```text
Checkpoints = [CosmosDB]{0,1,2,3,4}
```

The evaluator now accepts this form only when all of these checks pass:

1. The module is in the pinned dependency graph.
2. The operator has one nullary definition in that module.
3. The right-hand side is a finite literal.
4. The semantic contract stores the exact module and expression.
5. The generated TLC configuration keeps the original assignment unchanged.

Unknown modules, ambiguous operators, unsafe expressions, and changed values
fail before TLC runs.

## Frozen evidence

- Report: `registry/declared-surface-cosmos-module-scope-v1.json`
- Report SHA-256: `e750c6f04410cea94c974b4547edbd46cf648a33b6349d3ca22c63562e8d7048`
- Source SHA-256: `a713e4fef7e8047e4adf99b02f716410886adde0ff87eeb0de4d80953c567a43`
- Config SHA-256: `b138ad214a2c5a545eee02689d6e003c603e851e84916f260609e64615aeabd9`
- Contract SHA-256: `34ab021efca5415572d688d96ea8919ec650fc5e280bc404cd8a9ac4e445e073`
- Small config SHA-256: `51b50cc8186f0a82c020deaa5159e867e4f6045cf014b7f9373c4c6749b8dad0`
- TLA+ Tools: 1.7.4, SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`
- Local evaluator image ID:
  `sha256:808e876b0351137ba60aaede8ec4e2117f2fc2259acd536787318e3705a0a413`

The run used no network access inside the evaluator container.
