# Evaluator image pin

## Current local image

The current evaluator image is:

```text
tla-agent-bench@sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is also tagged `tla-agent-bench:contract-v2` and
`tla-agent-bench:local`. It was built on 2026-07-19 from evaluator source
commit `112cdd3` (`Validate development evidence consistency`). Commit
`798a260`, made immediately afterward, only exports the corresponding JSON
Schema and does not alter files copied into the image.

This pin replaces
`sha256:e1085480517b37f2d2234795588c2dd288d298f9ea73ec2e5c68085cabc9c462`.
The older image predates `observable.type_definitions` and the deterministic
state-count aggregation fix, so it must not be used for newly frozen evidence
or baseline calibration.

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
git checkout 112cdd3
docker build -f docker/Dockerfile -t tla-agent-bench:contract-v2 .
docker image inspect tla-agent-bench:contract-v2 --format '{{.Id}}'
docker tag tla-agent-bench:contract-v2 tla-agent-bench:local
```

The expected inspection result is:

```text
sha256:fa143043805f366c4ff75e892e727fea38646811cec28e4d952fcc4027850347
```

Host-side validation at the source commit passed all 46 tests. Direct TLA+ and
genuine PlusCal Byzantine Paxos goldens both passed all ten gates in this
image, exploring the same 423,617 deterministic aggregate distinct states.
Task-specific evidence records retain their own exact image and task digests.

This is currently a local content-addressed image, not a remotely published
registry artifact. Before public release, push an immutable registry manifest
for the same image, verify its pull digest from a clean host, and update this
document without replacing the historical local pin.
