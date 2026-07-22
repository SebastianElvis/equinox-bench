# Early breadth-task diagnostics

The breadth intake path deliberately separates artifact ingestion from benchmark
scoring. An imported upstream specification is not yet an NL-to-TLA+ evaluation
task: it may lack a complete prompt, observable interface, and hidden behavioral
oracle. The commands in this document therefore produce **diagnostic results
only**.

## Upstream artifact smoke check

```sh
uv run tlabench smoke-breadth-task \
  breadth-tasks/TASK/breadth-task.yaml \
  --timeout-seconds 120 \
  --output results/breadth-smoke/TASK.json
```

The command first verifies every imported file against its manifest SHA-256. It
then stages the declared TLA+ module closure in a temporary directory, runs SANY
on the declared root, and runs TLC once for each declared upstream
configuration. `--config UPSTREAM/PATH.cfg` may be repeated to select a subset.

The execution contract is fixed:

- TLA+ Tools 1.7.4 with SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`;
- one TLC worker;
- a TLC timeout of 120 seconds per configuration by default, configurable from
  1 to 600 seconds, and a SANY timeout capped at 60 seconds;
- a fresh temporary metadirectory and no modification of imported artifact
  bytes.

The JSON fields `official_pass` and `semantic_score` are always null. A true
`diagnostic_passed` means only that the byte-verified upstream artifact parsed
and its selected configurations exited cleanly.

## Candidate build/execution diagnostic

```sh
uv run tlabench diagnose-breadth-candidate \
  breadth-tasks/TASK/breadth-task.yaml \
  path/to/candidate \
  --timeout-seconds 120 \
  --output results/breadth-candidates/TASK.json
```

The candidate must contain a top-level `Solution.tla`. If a top-level
`Solution.cfg` exists, TLC runs it; `--config RELATIVE/PATH.cfg` selects another
candidate configuration. The diagnostic rejects symlinks, ambiguous module
filenames, more than 100 TLA+/CFG files, or more than 10 MiB of selected input.
The breadth task itself must have reached `prompt_ready` or `eval_ready`; this
prevents imported artifacts with no certified NL task from entering an agent
run accidentally.

This hook is intentionally not an evaluator. In particular:

- it does not feed the upstream configuration to an unrelated candidate API;
- it does not compare candidate and upstream traces;
- it does not detect stutter-only, accept-everything, or other vacuous models;
- it does not produce an official pass or semantic score.

Candidate results become scoreable only after the task has a prompt and
observable API plus bidirectional behavioral checks or equivalent hidden
positive/negative trace evidence. Aggregators must reject these diagnostic
records as benchmark scores.

These commands use timeout and input-size guards but are local developer
diagnostics, not a hostile-code sandbox. Run model-generated packages inside
the benchmark's networkless, resource-limited container when doing unattended
or public evaluation.
