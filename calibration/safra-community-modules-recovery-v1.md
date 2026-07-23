# Safra CommunityModules dependency recovery v1

The first exact `EWD998Small.cfg` probe did not reach semantic comparison.
Pinned SANY rejected both directions because the imported package omitted the
`Functions` module extended by `EWD998.tla`. The frozen diagnostic is
`registry/declared-surface-upstream-small-safra-v1.json`, SHA-256
`63a68c7d71cd5462a187b816c1d8641b0fe39fc8a66169274180dc8be2ba3005`.

The package now includes exact files from the same CommunityModules revision
already pinned by the TLA+ Examples dependency inventory:

- `Functions.tla`, SHA-256
  `b54ff63b7c76c327525c17c188d5f9f5e53d92f3fd701f5e2ba54f0f54391063`;
- its dependency `Folds.tla`, SHA-256
  `aa59063fd600bb640b2ae24dc85ef770277ef5bf7955092b76b8b471790086da`;
- the CommunityModules MIT license, SHA-256
  `f93a9309b13244337f55615e5b441ff00b124a1cd83c2f55924ba08fb0be42c7`.

No protocol transition or finite assignment changed. The missing-dependency
report is infrastructure evidence only; semantic status requires a new run.

## Sources

- [Pinned Safra root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998.tla)
- [Pinned Functions module](https://github.com/tlaplus/CommunityModules/blob/a20cc8eb2ee6e7140848ca511040cf283e9d7256/modules/Functions.tla)
- [Pinned Folds module](https://github.com/tlaplus/CommunityModules/blob/a20cc8eb2ee6e7140848ca511040cf283e9d7256/modules/Folds.tla)
