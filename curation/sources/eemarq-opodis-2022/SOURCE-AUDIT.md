# EEMARQ source audit

## Identity

- Title: *EEMARQ: Efficient Lock-Free Range Queries with Memory Reclamation*
- Authors: Gal Sheffi, Pedro Ramalhete, and Erez Petrank
- Venue: OPODIS 2022, LIPIcs volume 253, article 5
- DOI: https://doi.org/10.4230/LIPIcs.OPODIS.2022.5
- Paper: https://arxiv.org/abs/2210.17086
- Artifact: https://github.com/galisheffi/EEMARQ
- Audited artifact revision: `eb016e508308384b62fb2b071ed1dd8d88386169`
- Local paper SHA-256: `175155d3254080737365a19df5042e81a407bcc67d557de08d2143fa23c091ea`

## Rights

The OPODIS paper is published under CC BY 4.0. The audited GitHub
repository does not contain a `LICENSE`, `COPYING`, or equivalent grant at
the pinned revision. Therefore:

- the paper may be retained under `docs/related-work/` with attribution;
- the artifact may be inspected and cited as evidence;
- artifact source files must not be copied into this repository;
- the benchmark prompt and independently written oracle must contain no
  copied source code.

## Evidence extracted from the paper

The benchmark-worthy composition is the interaction of three mechanisms:

1. Updates are based on a Harris-style ordered list, but a removal takes
   effect at physical trimming rather than when a node is marked. Trimming
   replaces the successor with a new representative node whose immutable
   `prior` pointer links to the removed history.
2. A range query obtains a logical timestamp and traverses `next` and
   `prior` links to reconstruct the keys that were logically present at its
   linearization time. Update timestamps can be installed by a helper.
3. The VBR integration attaches birth epochs and pointer versions to nodes.
   A reader validates field accesses and `next`/`prior` dereferences, rolling
   back to a checkpoint when an address has been reused.

The paper states:

- Theorem 48: Algorithms 1 and 2 implement a linearizable map.
- Theorem 49: Algorithms 1 and 2 implement a lock-free map.
- Theorem 52: those algorithms integrated with the modified VBR scheme are
  safe, lock-free, and linearizable.

These statements are used only as oracle-design evidence. The benchmark
must independently validate its finite abstraction.

## Proposed benchmark abstraction

Use two clients, two ordinary keys, and a bounded pool of node identities.
Represent the head and tail sentinels explicitly. Bound timestamps and
reclamation epochs only after establishing that wraparound is outside the
modeled executions.

Required observable mechanisms should include:

- node lifecycle, key/value, marked/flagged state, `next`, `prior`,
  timestamp, birth epoch, and `next` version;
- global range timestamp and reclamation epoch;
- each client's operation, phase, local node references, checkpoint, and
  result;
- abstract-map membership and completed range-query result.

Candidate actions should expose insertion search/link/stamp, removal
search/mark/trim, range-query snapshot/scan/finish, retire/reallocate,
validation, and rollback. The exact action API is frozen only after the
oracle exists and every required action is reachable in the small model.

## Distinguishing obligations

Retain mutants only when TLC produces a projected distinguishing trace.
Initial high-value candidates are:

- treat marking as the removal linearization point;
- trim without creating the successor representative;
- omit the representative's `prior` link;
- follow only current `next` links in a range query;
- accept a node whose timestamp is newer than the query timestamp;
- prohibit helper timestamp installation;
- reuse an address without increasing its birth epoch;
- omit `next` pointer-version validation;
- validate a `prior` target against the wrong birth epoch;
- continue after a stale read instead of rolling back;
- roll back to operation start after a successful mark, losing the
  post-mark checkpoint;
- claim wait-freedom rather than aggregate lock-freedom.

## Scope exclusions

Version 1 should not model the optional external index, hardware weak
memory, probabilistic progress, or unbounded allocator behavior. It should
not claim source-code equivalence. The target is faithful finite
formalization of the paper's protocol-level state transitions and
linearizability/reclamation interaction.

## Curation status

Source identity, revision, rights, and theorem evidence are audited. The
task is not yet selected or frozen: an independent oracle, trace basis,
mutants, task prompt, and second-expert semantic review remain required.
