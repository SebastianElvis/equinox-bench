# MultiPaxos replicated-log task

This task was selected because it tests the semantic composition absent from
single-decree Paxos: one phase one activates a leader across multiple slots,
recovery selects a safe value independently per slot, decisions may be
learned out of order, and deterministic application cannot cross a log hole.

Exact pinned artifact, DOI, paper, license, assumptions, exclusions, source
ambiguities, and cryptographic digests are recorded in `SOURCE_AUDIT.md` and
`curation/fact-sheets/multipaxos-replicated-log.yaml`.
