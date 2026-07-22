# Evaluator security

Generation and scoring are separate trust domains. The agent sees only the
prompt, public task data, local documentation, and toolchain. Private modules
are mounted only after generation has ended.

On the supported macOS baseline host, generation occurs in a randomly named
temporary workspace outside the repository. The model CLI is a child of
`sandbox-exec` using `seatbelt-repository-deny-v1`, which denies all repository
reads and writes even when the model invokes an absolute shell path. A baseline
run without this recorded profile is ineligible. Other operating systems must
provide an equivalent external filesystem sandbox; the runner refuses to label
an unsandboxed run official.

Untrusted scoring uses the container profile in `docker/compose.yaml`: no
network, read-only root filesystem, all Linux capabilities dropped, no new
privileges, 256-process limit, 8 CPUs, 16 GB RAM, and an isolated temporary
filesystem. Production deployment must additionally enforce a 90-minute wall
clock limit, 20,000,000 model-token safety ceiling, and 300 agent tool calls
outside the container.

Before an official agent trajectory starts, the runner reads the Docker
daemon's effective `NCPU` and `MemTotal` capacity and records both values,
alongside the requested CPU and byte limits, in `run.json`. Capacity
attestation is fail-closed: an unreadable response, fewer requested CPUs, or
less requested memory makes that run ineligible for an official score. This
check exposed a daemon that reported 10 CPUs but only 8,321,515,520 bytes.
Docker Desktop has since been raised to a 16.5-GiB allocation and reports
17,250,099,200 effective bytes with 10 CPUs, sufficient for the
8-CPU/16-GiB profile. The supervised runner raises before creating a result
directory or launching the paid model CLI, so no trajectory is started under
an insufficient or unattested profile. The run must instead start on an
adequately provisioned daemon. This policy is confined to the supervised agent
runner; standalone curator invocations of `tlabench score` retain their
existing behavior.

Baseline aggregation also fails closed: a historical `run.json` without a
resource attestation is diagnostic-only and cannot enter the official
denominator. This intentionally invalidates the eligibility labels emitted by
the pre-attestation pilot runner without discarding its trajectories or
semantic calibration evidence.

The 90-minute limit applies to agent generation, not to the trusted
post-generation scorer. The scorer runs many TLC stages sequentially, each
with its task-declared timeout. Its outer Docker deadline is derived from the
sum of those check, trace-replay, and possible refinement limits plus bounded
startup and cleanup margin; it therefore cannot preempt a healthy inner stage.
If that aggregate backstop is reached, the wrapper force-removes the named
Docker container. Killing only the Docker CLI is insufficient because the
daemon-owned evaluator would otherwise continue with private mounts attached.
The requested TLC worker count is an explicit inner scorer argument and is
forwarded through the Docker boundary. The container CPU quota and TLC worker
count are separate controls and both are recorded by the scoring invocation.

The Python validator rejects symbolic links, path traversal, undeclared files,
unexpected file types, incorrect entry modules, and evaluator/submission
filename collisions. A submission may include a byte-identical copy of a
task-supplied public module so that local module resolution works; altered
copies and all private-file collisions are rejected. These checks are defense
in depth and do not replace the container boundary.

The private service must redact evaluator module names, trace states, mutant
identities, hidden regular expressions, and filesystem paths. Persist exact
container digest, evaluator version, agent/model version, seeds, token/tool
usage, and resource limits for reproducibility.
