# Hybrid Logical Clock source audit

## Identity

- Paper: *Logical Physical Clocks*
- Authors: Sandeep S. Kulkarni, Murat Demirbas, Deepak Madappa, Bharadwaj
  Avva, and Marcelo Leone
- Venue: OPODIS 2014, LNCS 8878, pages 17–32
- DOI: https://doi.org/10.1007/978-3-319-14472-6_2
- Technical report:
  https://cse.buffalo.edu/tech-reports/2014-04.pdf
- External PlusCal artifact: https://github.com/muratdem/HLC
- Audited external revision: `8af59b54db44656f34166019d8d0eb74314c0256`
- Official TLA+ Examples index revision:
  `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`
- Local paper SHA-256: `d64d003ab28f8ccd12861d385587a1002ce6d48fe9294e90b8e32e67dc222ee8`

## Rights

The paper carries ordinary publication copyright and is retained only in the
private research archive. The external repository says “MIT license” in its
README but does not contain a complete license notice at the audited revision.
The official TLA+ Examples repository is MIT-licensed, but its HLC entry is
only an index pointing to the external repository. Consequently, the
benchmark may inspect and cite the external modules but should independently
write its prompt, oracle, tests, and PlusCal example rather than copy those
files.

## Source semantics

Each node has an imperfect physical clock `pt` and a hybrid timestamp `(l,c)`.
Physical clocks remain within a finite synchronization uncertainty but can
advance at different rates. The timestamp is ordered lexicographically.

For a local or send event:

- save the old `l`;
- set `l` to the maximum of old `l` and current physical time;
- increment `c` when `l` stayed unchanged, otherwise reset `c` to zero.

For a receive event with message timestamp `(lm,cm)`:

- set `l` to the maximum of old `l`, `lm`, and current physical time;
- if both old `l` and `lm` equal the new maximum, set `c` to
  `max(old c, cm)+1`;
- if only old `l` equals the maximum, increment old `c`;
- if only `lm` equals the maximum, set `c` to `cm+1`;
- otherwise reset `c` to zero.

The paper proves causality preservation (`e` happens before `f` implies the
timestamp of `e` is smaller), `l >= pt`, and bounded displacement/counter
properties under its synchronization assumptions. The artifact includes a
naive one-component clock with a long counterexample in which message
circulation drives logical time unboundedly ahead of physical time.

## Proposed public task

Create `hybrid-logical-clock` as a medium public development task. Use two or
three nodes, explicit queued messages rather than the artifact's last-message
mailboxes, bounded physical advancement respecting the uncertainty limit, and
fine-grained local/send/receive actions. Expose event histories or predecessor
links so hidden checks can verify causality rather than only current clock
bounds.

The task should distinguish:

- incrementing `l` on every event as in the naive clock;
- failing to reset `c` when physical time becomes the maximum;
- omitting `cm` when old and message logical parts tie;
- using `cm` when only the local logical part is maximal;
- accepting a receive timestamp smaller than its causal send;
- overwriting rather than queueing independently delayed messages;
- permitting physical clocks outside the synchronization envelope;
- comparing only `l` and ignoring `c`;
- claiming that equal timestamps imply causality rather than concurrency; and
- omitting weak fairness required for bounded-run termination.

## Curation status

Source identity, paper semantics, artifact revision, naive counterexample, and
license boundary are audited. The public task has not yet been constructed or
frozen.
