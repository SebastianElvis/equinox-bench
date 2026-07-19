# Chang–Roberts election machine audit

Status: `machine_audited_pending_independent_expert_review`.

## Frozen evidence

- Task digest:
  `sha256:d1cba761f2fb12f4f557f115d1a8bcdf86f75ca5713cdfeff2cc9ec826f8b001`.
- Evaluator image:
  `tla-agent-bench@sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347`.
- Oracle SHA-256:
  `709984465c3dabcf9aa49d127716c9bfeff2ee94e940556d7f2699f32b1973aa`.
- The direct and genuine PlusCal submissions pass all ten mandatory gates in
  the digest-pinned, network-disabled evaluator. Their final task and
  submission digests are recorded in
  `curation/mutants/chang-roberts-election/*-final-docker-score.json`.
- All 40 trace witnesses (20 positive and 20 distinct negative) are machine
  validated with per-witness replay digests in `trace-audit.json`.
- All 14 retained semantic mutants are killed (kill rate 1.0). The suite
  includes ordering, forwarding, comparison, consumption, participation, and
  fairness errors.
- Four fairness/lasso cases cover fair hidden progress, candidate-declared
  progress, an unfair starvation counterexample, and the vacuous
  no-initiator execution. The controlled variants live in curator-only
  evidence and are not candidate-independent hidden checks.
- Both candidate-property counterfactuals are rejected specifically at the
  liveness gate: `Liveness == FALSE` and unconditional eventual election.

The 14 mutant scores evaluated digest
`sha256:339edb7830bbe1643fc9387aa1cc4dce68e94e9dacf8d909372bb8f193f977de`.
Recording their result digests in `private/mutants.yaml` produced the frozen
task digest above. `audit.json` and `validation-summary.json` are
byte-identical and record both values.

Evidence SHA-256 digests:

- trace audit:
  `ff5d19f9e2250b48467bad0ea3077474a64db3b2839ec75320f4a3f83576d661`;
- mutant audit:
  `776a360e6177b2b3962402f57f81354892b05cf6f8f1c7f5744e037b65d3b1b7`;
- validation summary:
  `776a360e6177b2b3962402f57f81354892b05cf6f8f1c7f5744e037b65d3b1b7`;
- fairness audit:
  `8e14d42e5ef0c377a84d4721b48ca3b843cb1851e97065b03dc71f6956e85c1c`;
- direct Docker score:
  `db976b7672f5cece547321596ab57ed9d468344ac65a78807905ae3a96c242bf`;
- PlusCal Docker score:
  `b64c611281535899c08c8fc6480ccc3e9c9b89a23fa814be150125568d8bd35d`;
- `Liveness == FALSE` Docker counterfactual:
  `2150641d784fd7c41447120d39c86e83209d56f7cf3f1e898dbdcbb1b95d1ad1`;
- unconditional-election Docker counterfactual:
  `5a338c32c6d780c9f00565646af81e7cf9e23a6f2aa15d353cb310d1d99cb77a`.

## Observable API audit

The public task manifest exposes the exact representation consumed by
`private/Check.tla`:

- `pc` maps every node to the quoted string `"Start"` or `"Receive"`;
- `state` maps every node to `"cand"`, `"lost"`, or `"won"`; and
- each `msgs[n]` is a subset of `{Id[i] : i \in 1..N}`, where `Id` is a
  required public operator.

Contract lint checks all four observable variables and reports no issues.
The message type intentionally refers to public `Id`; it does not replace
identifier values with node indices or a private helper.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (one node) | 5 | 5 |
| small (three nodes) | 227 | 137 |
| medium (four nodes) | 1,586 | 747 |

The direct submission's exhaustive diagnostics record 108 small-scope and 690
medium-scope `Start` transitions, plus 111 small-scope and 880 medium-scope
`Handle` transitions.

## Fairness controls

Under per-node weak fairness, both the independently defined hidden progress
property and the candidate's conditional `Liveness` pass. Removing fairness
produces a TLC temporal counterexample after 227 generated states: a surviving
identifier remains pending while the behavior stutters. Constraining the
initial state to contain no initiators exhausts 8 distinct states and passes,
because the source-justified progress claim is conditional.

## Reproduction

```sh
uv run tlabench validate-task tasks/dev/chang-roberts-election --private
uv run tlabench audit-evaluator-api tasks/dev/chang-roberts-election
uv run tlabench audit-traces tasks/dev/chang-roberts-election \
  tasks/dev/chang-roberts-election/oracle --jobs 1 \
  --output curation/mutants/chang-roberts-election/trace-audit.json

uv run tlabench score tasks/dev/chang-roberts-election \
  examples/submissions/chang-roberts-election/direct \
  --docker \
  --image tla-agent-bench@sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347 \
  --curation --workers 4 \
  --output curation/mutants/chang-roberts-election/direct-final-docker-score.json
```

The Docker scorer runs with networking disabled. The same command is used for
the PlusCal submission. No independent Expert B review is claimed.
