# Independent evidence review

This review is separate from the generator and from TLC replay. The reviewer
read each action sequence against the frozen oracle transition relation,
checked that the prose description matches the last transition, and classified
the witness before inspecting the machine verdict.

## Positive witnesses

| Witnesses | Independent semantic check |
|---|---|
| `positive-begin-remove`, `positive-search-remove`, `positive-mark-remove` | Present low key, saved head predecessor, and post-mark checkpoint follow in order. |
| `positive-prepare-trim`, `positive-commit-trim` | The free copy represents the unmarked high successor; commit replaces exactly victim plus successor. |
| `positive-helper-stamp-trim`, `positive-owner-completes-trim` | A different process installs the timestamp and map version; the owner only observes and completes. |
| `positive-retire-victim`, `positive-reallocate-victim` | Only an unlinked victim retires; reuse increments both epoch and birth and clears incarnation fields. |
| `positive-begin-range`, `positive-read-next`, `positive-validate-next`, `positive-collect-range`, `positive-finish-range` | The initial range captures timestamp 1, validates both initial links, collects exactly both keys, and finishes at tail. |
| `positive-follow-prior`, `positive-validate-prior`, `positive-prior-snapshot-finishes` | A trim stamped after the captured query is skipped through its victim history, reconstructing the pre-trim two-key version. |
| `positive-prior-reuse-detected`, `positive-range-rollback` | Reuse makes the saved prior incarnation invalid; validation records failure and rollback clears the partial result at head. |
| `positive-begin-insert`, `positive-search-insert`, `positive-link-insert` | Reinsertion begins only after timestamped absence, saves head/high adjacency, and publishes a node whose prior is the old high node. |
| `positive-helper-stamp-insert`, `positive-owner-completes-insert` | A non-owner linearizes insertion, updates all unused map versions, and the owner subsequently completes. |

All 24 positive sequences were then replayed from `Init`; TLC reached the
monitor's `TraceNotCompleted` violation for every sequence. Their individual
result digests are stored in `traces.yaml` and the complete records are in
`trace-audit.json`.

## Negative witnesses

| Witnesses | Independent semantic check |
|---|---|
| `negative-insert-present`, `negative-remove-tail-adjacent`, `negative-remove-unstamped-insert` | Reject logical presence, the excluded tail-adjacent removal, and removal before insertion linearization. |
| `negative-search-insert-idle`, `negative-link-without-search`, `negative-mark-without-search` | Reject missing operation/search phases. |
| `negative-prepare-live-address`, `negative-commit-before-prepare` | Reject overwrite of a live address and commit without a prepared copy. |
| `negative-nonowner-completes-stamped-update`, `negative-stamp-free` | Reject completion by a process without the owner record and timestamping a node without an update. |
| `negative-range-at-clock-bound`, `negative-read-next-idle`, `negative-validate-next-before-read` | Reject clock wrap and traversal steps without their read phases. |
| `negative-follow-prior-visible-node`, `negative-validate-prior-before-read`, `negative-collect-too-new` | Reject history traversal for a visible node, validation without a prior read, and collection of a newer version. |
| `negative-finish-before-tail`, `negative-retire-live`, `negative-reallocate-unlinked`, `negative-rollback-without-failure` | Reject early completion, lifecycle skips, and rollback without validation or epoch failure. |

All 20 negative sequences were exhaustively replayed; TLC completed normally
without reaching the monitor completion state for every sequence. The
parallel four-job audit once produced three TLC infrastructure exits (`150`);
the required serial rerun validated 44/44 witnesses and is the retained audit.

## Coverage conclusion

The corpus covers every one of the 19 required actions. It includes all
semantic discriminators called out in the prompt: successor copy, helped
timestamp installation, immutable prior history, current and captured map
versions, next/prior validation differences, retire/reuse, validation failure,
and rollback. The evidence remains intentionally safety-only.
