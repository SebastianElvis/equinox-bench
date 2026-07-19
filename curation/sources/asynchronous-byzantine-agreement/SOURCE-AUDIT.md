# `aba-asyn-byz` source audit

## Identity and rights

The source artifact is the official TLA+ Examples module
[`aba_asyn_byz.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/aba_asyn_byz.tla),
pinned at commit `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. It is
MIT-licensed and attributed to Thanh Hai Tran, Igor Konnov, and Josef Widder.

The module cites Gabriel Bracha and Sam Toueg, “Asynchronous Consensus and
Broadcast Protocols,” *Journal of the ACM* 32(4), 824–840, 1985,
[DOI 10.1145/4221.214134](https://doi.org/10.1145/4221.214134).

## Semantic correspondence

The artifact encodes one candidate value from Figure 3:

- initial local `V1` means the candidate reached a correct process;
- `nSntE`/`nSntR` count ECHO/READY sent by correct processes;
- per-process receive counters may include up to the number of Byzantine
  processes;
- ECHO is sent initially or after `(N+T+2) div 2` ECHOs or `T+1` READYs;
- READY is sent after the same amplification alternatives;
- acceptance occurs after `2T+1` READYs.

The artifact nondeterministically marks up to `F <= T` initially located
processes Byzantine. The benchmark instead fixes `Faulty` as a configuration
constant and exposes authenticated sender identities, preserving the same
threshold contribution while making duplicate counting and forgery testable.

## Fairness

The artifact applies weak fairness to an existential aggregate of
correct-only receive and local actions. The benchmark uses the operationally
stronger, explicit channel interpretation: weak fairness per correct sender,
receiver, message kind, and local enabled action. Byzantine messages and the
transmitter action remain unfair.

This is a deterministic benchmark strengthening, not an exact transcription
of either the artifact fairness or the paper's probabilistic fair-scheduler
definition. It is sufficient for correct-transmitter validity and relay, but
does not imply progress for every Byzantine-transmitter behavior.

## Ambiguity resolution

Repository naming suggests general asynchronous Byzantine agreement, but the
module has no value variable and cannot express two correct processes deciding
different values. Its `Agreement_Ltl` says that if one correct process accepts
the represented value, all correct processes eventually accept that same
represented value. We therefore describe it as a one-value projection and do
not use it to score Byzantine agreement or binary-consensus agreement.
Cross-value ECHO/READY exclusivity and the quorum-intersection argument that
prevents correct READY messages for different values are outside the state
space.
