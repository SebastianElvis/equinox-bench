# Evaluator image pin

## Current local image

The current evaluator image is:

```text
tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is also tagged `tla-agent-bench:refinement-budget` and
`tla-agent-bench:local`. It was built on 2026-07-19 from evaluator source
commit `164023f` (`Budget generated refinement compositions`).

This pin replaces
`sha256:978292d42f94bc8f1be38665fec1d997085e267d893c10fc43d83d78e383f9f6`.
The current image retains that version's task-derived outer deadline, named
container cleanup, observable type contracts, and deterministic state-count
aggregation. It additionally forwards the requested TLC worker count through
the Docker boundary and gives evaluator-generated candidate/oracle refinement
compositions twice the task's small-stage timeout. The candidate and oracle
small executions themselves retain the task's strict declared timeout.

## Toolchain contents

- Python 3.12.11 slim Bookworm base, digest-pinned in `docker/Dockerfile`;
- Eclipse Temurin Java 21 JRE, digest-pinned in `docker/Dockerfile`;
- TLA+ Tools 1.7.4 with SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`;
- `tla-agent-bench` evaluator installed from the committed `pyproject.toml`
  and `src/` tree.

The build requires network access to fetch the pinned TLA+ Tools JAR. Scoring
uses `docker run --network none`, a read-only root filesystem, dropped
capabilities, a PID limit, and explicit CPU and memory limits.

## Reproduction and inspection

```sh
git checkout 164023f
docker build -f docker/Dockerfile -t tla-agent-bench:refinement-budget .
docker image inspect tla-agent-bench:refinement-budget --format '{{.Id}}'
docker tag tla-agent-bench:refinement-budget tla-agent-bench:local
```

The expected inspection result is:

```text
sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69
```

The sandbox, agent-runner, toolchain, contract, curation, registry, result,
statistics, and trace regression suites pass at this source revision.
Exact-image Red Belly goldens at task digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`
pass all ten gates with eight TLC workers:

- direct TLA+ result SHA-256
  `e0088a992c69bc91268effaba2d642f4d68784844002768f835a0dc94b396b35`;
- genuine PlusCal result SHA-256
  `43f013073fc0b2798059c3d0465aa5de9f99304b36009769a537ee8e1809d7f1`.

The direct small execution and both refinement directions each exhaust
817,284 distinct states in 55–63 seconds. The PlusCal small execution remains
under the public 120-second limit; its generated two-model refinement uses the
separate derived allowance. Both modes admit all 28 scored positive checks,
reject all 23 negative checks, and pass the same safety, liveness, and
robustness gates. Task-specific evidence records retain their own exact image
and task digests.

This is currently a local content-addressed image, not a remotely published
registry artifact. Before public release, push an immutable registry manifest
for the same image, verify its pull digest from a clean host, and update this
document without replacing the historical local pin.
