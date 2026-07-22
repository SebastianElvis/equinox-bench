# Evaluator image pin

## Current local image

The current evaluator image is:

```text
tla-agent-bench@sha256:418dccb20b60710e83b21f637773eb83bfc55a636c292471886f701f704e9f66
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is tagged `tla-agent-bench:local` and
`tla-agent-bench:semantic-current`. It was built on 2026-07-22 from source
commit `d5bca7f` (`Support auxiliary state in semantic comparison`). The build context
was created with `git archive`, so uncommitted workspace files were excluded.

This pin replaces local image
`sha256:05940031580ef2166ae44126ef5ea97e51fe4e058323f9be9ac29655e6d4b1ae`.
The current image includes bounded weak trace comparison for legal auxiliary
state, the breadth-agent runner, diagnostic resource controls, and deterministic
lifecycle support from committed HEAD.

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
git checkout d5bca7f
docker build -f docker/Dockerfile -t tla-agent-bench:local .
docker tag tla-agent-bench:local tla-agent-bench:semantic-current
docker image inspect tla-agent-bench:local --format '{{.Id}}'
```

The expected inspection result is:

```text
sha256:418dccb20b60710e83b21f637773eb83bfc55a636c292471886f701f704e9f66
```

Focused config-binding, semantic-engine, promotion, frontier-freezing, and
lifecycle tests pass at this source revision. The full release suite must run
again after the scored set is frozen.

Historical exact-image Red Belly goldens at task digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`
passed all ten gates with eight TLC workers on the prior pinned image:

- direct TLA+ result SHA-256
  `e0088a992c69bc91268effaba2d642f4d68784844002768f835a0dc94b396b35`;
- genuine PlusCal result SHA-256
  `43f013073fc0b2798059c3d0465aa5de9f99304b36009769a537ee8e1809d7f1`.

Those historical direct executions and both refinement directions each exhaust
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
