"""Run modes: how the harness turns a task into one supervised agent run.

One run: `spine` holds the shared steps, `public_task` holds the redacted view
that the agent may see, and `scored` and `diagnostic` are the two modes. They
make different claims. `scored` applies the oracle, so its record can claim
`official_pass`. `diagnostic` applies the build probe only, so its record pins
`official_pass` to `None`. A bounded execution is not semantic validation.

Many runs: `batch` selects tasks by dataset property, plans one slot for each
task and seed, and executes them.

`sidecar` runs the semantic evaluator for one slot in a container. That
evaluator reads the public `analysis/` contract, not the private evaluator
data, so it stays outside `evaluator/`.

This package guards no trust boundary, so it re-exports nothing. Import the
submodule you need.
"""
