# Refreeze status

The executable refreeze is complete at task digest
`sha256:2ef4d96840b2a6e59078ad47e5e3e290fbd0a9f5b33e858f74c04f904dee76f1`.

The canonical direct oracle has been restored byte-for-byte after the
candidate-property controls; its `Solution.tla` SHA-256 is
`c972ce20ed8a384d786b0f4d4fea5213ae10bdc472f147f6205e20351a9fcd3d`.

Authoritative evidence:

- 40/40 projected traces pass;
- 12/12 semantic mutants are killed at common evaluated digest
  `sha256:241db8f3b41977050e69cafee5ce5096fc8818afe581f90f8a68acc201d7c915`;
- direct TLA+ and genuine translated PlusCal pass all ten gates locally and
  in the pinned networkless Docker image;
- direct and PlusCal each produce 3,267,765 aggregate distinct-state
  observations across evaluator checks;
- `Safety == FALSE` fails only safety;
- `Liveness == FALSE` fails only liveness;
- `lint-contract`, private task validation, both submission validations, and
  evaluator-API isolation all pass.

See `PRE-TLC-AUDIT.md` for exact result hashes, configuration state counts,
the fairness-preserving PlusCal construction, and provenance.
