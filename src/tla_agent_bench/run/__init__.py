"""Run modes: how the evaluation system turns a task into one supervised agent run.

One run: `workflow` holds the shared steps, `public_task` holds the redacted view
that the agent may see, and `scored` and `diagnostic` are the two modes. They
make different claims. `scored` applies the evaluator, so its record can claim
`official_pass`. `diagnostic` applies the build probe only, so its record sets
`official_pass` to `None`. A bounded execution is not behavior validation.

Many runs: `batch` selects tasks by dataset property, plans one run for each
task and seed, and executes them in the diagnostic mode. `stages` does the same
for the scored mode and splits it into four resumable stages, plan, generate,
score, and report, so a caller can re-score archived submissions or re-derive
the reported rates without regenerating anything.

Generation and evaluation are separate steps in both modes. `artifacts` holds
the file contract between them: a run record states what the agent did, and
each evaluator writes its own record beside it. `evaluate` applies the
diagnostic evaluators to saved candidates, and the `score` stage of `stages`
applies the official evaluator. `scheduler` runs either one at a chosen width.

`evaluator_process` runs the behavior evaluator for one run in a container. That
evaluator reads the public `analysis/` contract, not the private evaluator
data, so it stays outside `evaluator/`.

This package guards no trust boundary, so it re-exports nothing. Import the
submodule you need.
"""
