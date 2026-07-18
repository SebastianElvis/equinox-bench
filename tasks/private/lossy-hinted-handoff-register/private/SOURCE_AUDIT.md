# Source Audit

All network retrievals used anonymous HTTPS. No credentials or authenticated
API were used.

| Source | Pinned identity | License/redistribution decision | Local evidence |
|---|---|---|---|
| Dynamo paper | DOI `10.1145/1294261.1294281`; author-hosted PDF fetched from `https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf` | Copyrighted paper retained only in the repository's private related-work archive for research auditing; benchmark prose and code are newly authored. | `docs/related-work/Dynamo_Amazons_Highly_Available_Key_Value_Store_SOSP_2007.pdf`; SHA-256 `5cacd624cd7bfd37e3d22e04d8c2e347a49579d2927dbb06f40a89c0bcd40bd4`; `%PDF-1.3`; 16 pages. |
| Official TLA+ Examples | Git commit `47b0e2cc0268836b89f5ce451f38e5df5f1cf773` | Repository `LICENSE.md` declares MIT for examples. Its VoldemortKV directory is an index README, not a copied oracle. | `curation/sources/tlaplus-examples/specifications/VoldemortKV/README.md` |
| Murat Demirbas PlusCal examples | Git commit `559f4b1e1956999fe8751acc3720b671822d21f8` | `VoldemortKV/README.md` explicitly says MIT, while GitHub repository license metadata is null. Used as non-copied lineage evidence only. | Direct pinned link in `RATIONALE.md`; no upstream TLA+ source redistributed in this task. |

The task is therefore classified as an artifact-informed `new_oracle`.
