# Disk Paxos source audit

The primary source is Gafni and Lamport's 2003 journal paper. The secondary
source is the TLA+ Examples transcription pinned at commit
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`, licensed MIT. Its README says the
specifications were manually reconstructed because the original source was
not found.

Audit decisions:

- Correct the transcription's `S union T # {}` quorum formula to the paper's
  required `S intersection T # {}`.
- Follow the precise appendix recovery formula: select a recovered block at
  maximum `bal`, then choose `mbal` above all read `mbal` values. The paper's
  informal prose says maximum `mbal`; the prompt discloses this discrepancy.
- Preserve a local block's `bal` and `inp` when voluntarily starting a higher
  ballot in phases one or two.
- Require the same completed disks to contain the owner's write followed by
  reads of every other owner's block.
- Model failure as erasing all volatile state and current output while leaving
  disk blocks unchanged, followed by mandatory phase-zero recovery.
- Check agreement historically because failure can erase current outputs.
- Treat the appendix and artifact as safety specifications only. Liveness is
  conditional on a stable leader, individual operation fairness, a readable
  and writable quorum, stopped competitors, and fresh owned ballots.

The paper is Springer-copyrighted and no open redistribution grant was found.
The archived PDF is therefore an internal audit input, not a release asset.
