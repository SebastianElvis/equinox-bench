# Selection rationale

NanoBlockchain is selected because the exact upstream package is ready for
bounded execution and has clear provenance. It tests whether an agent can
formalize a blockchain-shaped distributed data structure rather than another
voting protocol.

The model is useful for benchmark diversity. Each node owns a key, blocks are
signed and sent to every node, and nodes validate received blocks separately.
The account-chain structure records action order, while the checker gives the
hash function a finite executable meaning. These interactions should expose
errors in signatures, source links, balances, broadcast, and local processing.

The official small configuration is retained unchanged. Its upstream manifest
reports 6,083 generated states, 3,003 distinct states, and depth 7. We do not
replace its constants or properties with easier benchmark settings.

The protocol file describes itself as outdated and mainly useful as a modeling
example. The benchmark therefore evaluates reconstruction of this pinned
formal model. It does not claim to describe the current Nano protocol.

## References

- [Pinned source directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain)
- [Pinned result manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/NanoBlockchain/manifest.json)
- [Pinned MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
