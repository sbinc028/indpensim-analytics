# Data rights, provenance, and attribution — public release gate

**Review date:** 2026-12-21. **Decision:** publication pending verification of the exact CSV lineage. Data files have been omitted from this distribution. This is a conservative packaging decision, **not** a claim that the authoritative IndPenSim dataset cannot be redistributed.

## Authoritative references

1. **Published 100-batch data:** Stephen Goldrick (2019), *Data for: Modern day monitoring and control challenges outlined on an industrial-scale benchmark fermentation process*, Mendeley Data, version 1, DOI [10.17632/pdnjz7zz5x.1](https://doi.org/10.17632/pdnjz7zz5x.1). **License shown on the dataset's own record: CC BY 4.0** (https://data.mendeley.com/datasets/pdnjz7zz5x/1). This license generally permits redistribution and adaptation with attribution, license link and indication of changes. Confirm that any files selected actually belong to that record.
2. **Associated scientific article:** Goldrick, S., Duran-Villalobos, C. A., Jankauskas, K., Lovett, D., Farid, S. S., Lennox, B. (2019), *Modern day monitoring and control challenges outlined on an industrial-scale benchmark fermentation process*, *Computers & Chemical Engineering*, DOI [10.1016/j.compchemeng.2019.05.037](https://doi.org/10.1016/j.compchemeng.2019.05.037).
3. **Earlier simulator paper:** Goldrick, S. et al. (2015), *The development of an industrial-scale fed-batch fermentation simulation*, *Journal of Biotechnology*, 193, 70–82. Original simulator site cited by the dataset: http://www.industrialpenicillinsimulation.com/.
4. **Creator-linked notebook:** https://github.com/StephenGoldie/indpensim-notebook — reproducing/plotting notebook linked by the dataset landing page. No license was identified on the browsed repository listing; **do not copy notebook code without permission/license verification**.
5. **Simulator code:** A separate MATLAB IndPenSim distribution has been described as BSD-3-Clause (e.g. https://penicillium.readthedocs.io/en/latest/licensing/). **Not the same license as the Mendeley dataset.** No original simulator MATLAB or third-party notebook code is included in this project.
6. **CC BY 4.0 legal text:** https://creativecommons.org/licenses/by/4.0/legalcode ; https://creativecommons.org/licenses/by/4.0/ .

## Provenance gap in the supplied RC1

The original project investigation (`docs/DATA_VALIDATION.md`) calls `data/batches.csv` and `data/statistics.csv` **user-supplied preprocessed exports reportedly converted from a third-party `foundation-models/golden-batch-sentinel-data` Parquet distribution**. Neither an authenticated upstream file mapping nor an independently reproduced transformation back to the original Mendeley deposit has been supplied. Therefore the Mendeley license alone is **not sufficient proof of rights/lineage for these precise CSV bytes**, even though the authoritative deposit is CC BY 4.0. A third-party redistribution/license claim cannot extend rights that the distributor did not possess. The dataset's simulated nature should not be confused with direct manufacturing records.

| Artifact | Publication decision | Basis |
|---|---|---|
| `data/batches.csv`, `data/statistics.csv` | **Excluded** | Exact third-party-derived provenance and attribution unresolved |
| `output/observations.parquet`, `output/batches.parquet` | **Excluded** | Derived from those CSVs; changing format does not resolve data rights |
| `output/manifest.json` | **Excluded from runnable data bundle**; expected hashes documented below | Manifest references omitted artifacts; regenerate with local ingest |
| `data/variable_metadata.csv` | **Included** | Project-authored display/provenance metadata; names trace to externally sourced headers and are attributed here; scientific unit statuses remain qualified |
| `docs/validation_summary.json`, `docs/PERFORMANCE_RC1.json` | **Included** | Project-generated aggregated audit/benchmark evidence; no raw rows |
| Project Python modules/tests | **Included** | No imported simulator or notebook code identified in targeted review; ownership review still required |

### RC1 input fidelity checkpoints (not substitutes for rights verification)

- `data/batches.csv`: SHA-256 `1888420947730d166604453bb206275065fd07476e4fb8a61388dae4c1bcea7a` ; 113,935 records.
- `data/statistics.csv`: SHA-256 `98325595f0cdd2d6ee06bff69d293aed738e6614c2d508d862138cc03f43011b` ; 100 records.
- `output/observations.parquet`: SHA-256 `0b0194d00cef6d5eab4ae714ed5d47274d9c9b4e5bdc8fe143e410e8da3385bb`.
- `output/batches.parquet`: SHA-256 `aee047f7885c05eba7bca3cf40fe409991c417e23214f0ef863e92268711275e`.
- `data/variable_metadata.csv`: SHA-256 `d720090f5ce7cac5a0f35d6523e6c1c9fc53876bd733f6b373cfcf7f19575817`.

## Local preparation; not a guaranteed direct Mendeley conversion

1. Obtain the original 100-batch data from the Mendeley DOI above; credit the data creator, original paper, CC BY 4.0 license, link, and any modifications.
2. Consult the creator's notebook and format descriptions for scientific context **without copying unlicensed code**.
3. Prepare `data/batches.csv` and `data/statistics.csv` with the exact expected source headers and **original concatenated row order**, matching `docs/DATA_VALIDATION.md` and the two original-input SHA-256 hashes above if reproducing the RC1 scientific validation. This project's repository does **not** currently contain a script to generate the two exact CSVs from Mendeley's raw source. A direct download and rename is **not** established to work.
4. If you have lawful access to a copy of the RC1 datasets, place them locally under `data/`; the two paths are ignored by Git. Validate hashes before interpreting results. Do not redistribute the private RC1 ZIP without checking rights.
5. Execute the documented validation and ingestion commands. The manifest records both source and output hashes; regenerated Parquet file hashes may change across compatible engine versions even if decoded numerical values are identical.

**Publication blockers:** establish and document the exact CSV conversion and permission chain (or create and independently validate a new ingestion/preparation path from original licensed data); confirm original project code copyright holder's chosen license; perform a fresh clean-machine end-to-end test with legally obtainable data. None is silently considered complete.

## Verified local Parquet identity and reproducible conversion (2026-12-21)

User-provided Parquet files have these SHA-256 hashes:

- `batches.parquet`: `704843412cdf370a54fb19c72f5bbeeeb7989195607930dee9a2eb062acfa124`
- `statistics.parquet`: `e6df6081c6e500784a808fdf992334f020fb5355a0a3d6ac30a872be400ffe4c`

Reported distribution: https://huggingface.co/datasets/foundation-models/golden-batch-sentinel-data/tree/main/indpensim . Earlier review reported matching upstream checksums; **this patch independently checked the uploaded local hashes, but did not re-fetch upstream files**. The third-party repository's declared CC BY 4.0 does not itself prove that its data conversion was authorized. Credit the original Mendeley dataset and the Hugging Face distributor; retain links and any notices from the distributor.

Run `python scripts/prepare_hf_data.py --source <folder> --destination data` after obtaining the two Parquet files. Script checks the exact input hashes, converts without modifying the original Parquet files, and refuses to overwrite existing CSVs. The output CSV hashes and numerical equivalence to RC1 **have not been independently verified in this build environment** because PyArrow is unavailable. Validation and ingestion remain required. No raw data is shipped.
