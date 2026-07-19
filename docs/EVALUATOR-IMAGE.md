# Evaluator image pin

## Current local image

The current evaluator image is:

```text
tla-agent-bench@sha256:978292d42f94bc8f1be38665fec1d997085e267d893c10fc43d83d78e383f9f6
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is also tagged `tla-agent-bench:stage-timeouts` and
`tla-agent-bench:local`. It was built on 2026-07-19 from evaluator source
commit `a5b29b4` (`Derive sandbox timeout from task stages`).

This pin replaces
`sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347`.
That image correctly implemented observable type definitions and deterministic
state-count aggregation, but imposed a fixed 900-second host timeout on every
scoring run. The current image derives the outer deadline from all declared
stages, trace replays, and refinement checks. It also names each container and
force-removes it if that outer deadline is exceeded, preventing a killed Docker
client from leaving a daemon-owned evaluator container behind.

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
git checkout a5b29b4
docker build -f docker/Dockerfile -t tla-agent-bench:stage-timeouts .
docker image inspect tla-agent-bench:stage-timeouts --format '{{.Id}}'
docker tag tla-agent-bench:stage-timeouts tla-agent-bench:local
```

The expected inspection result is:

```text
sha256:978292d42f94bc8f1be38665fec1d997085e267d893c10fc43d83d78e383f9f6
```

Host-side validation at the source commit passed all 48 tests. An official
Red Belly golden run remained under wrapper control for approximately 18
minutes, past the former 900-second limit, and terminated normally with
structured results. Its semantic trace, safety, liveness, and robustness
checks passed; three declared 120-second small-scope checks timed out and
therefore correctly made the task fail. This run validates the repaired
outer-wrapper behavior while also demonstrating that task-local stage limits
remain authoritative. Task-specific evidence records retain their own exact
image and task digests.

This is currently a local content-addressed image, not a remotely published
registry artifact. Before public release, push an immutable registry manifest
for the same image, verify its pull digest from a clean host, and update this
document without replacing the historical local pin.
