# Latest Windows acceptance update (2026-12-21)

Owner reported a fresh extracted installation with dataset conversion, ingestion, and full regression suite: **105 passed, 0 failed, 15 Pandas compatibility warnings**. The initial 2 missing-output failures were resolved by running ingestion. Six actual Streamlit screenshots are included under `docs/screenshots/`. This supersedes the earlier outstanding Windows-test and screenshot checklist items below. Data are not bundled; SHA-256-gated preparation remains required. Remaining actions: confirm preferred MIT copyright identifier, inspect the final GitHub upload, and explicitly approve public visibility.

---

# V1.0 packaging verification — 2026-12-21

**Status: V1.0 RELEASE CANDIDATE — PUBLICATION BLOCKED.** The supplied RC1 ZIP, not the separately attached older project state, is the sole baseline.

## Build-environment checks on the complete *private* RC1 dataset

| Check | Result | Caveat |
|---|---|---|
| Regression suite `python -m pytest -q` | **99 passed, 5 skipped, 0 failed** | Missing DuckDB/PyArrow in this Linux environment; no tests edited |
| Independent scientific checks | Included in 99 passes; Parquet decoded comparison skipped | See `tests/test_rc1_independent.py` / engineering report |
| Python compilation | PASS | Syntax only, not a graphical run |
| Baseline manifest source and Parquet SHA-256 | PASS | Hashes do not resolve licensing |
| Original source code numerical changes | NONE | No production `.py` source edited in this preparation |
| Dependency definitions | Same versions/ranges as RC1; package version remains `1.0.0rc1` | No claim of full resolved dependency compatibility or fresh Windows installation |
| Public package data safety | Source CSV/Parquet omitted; metadata and aggregate validation records retained | No startup without local data acquisition/ingestion |
| Windows acceptance | **USER-REPORTED COMPLETE**, not rerun here | No local logs/screenshot evidence supplied with this RC1 |

## Gates to FINAL / public repository

- [ ] Identify and document lawful exact export chain for the two source CSVs (or independently reproduce/validate a directly licensed preparation path); include attribution and notice with any data ultimately shipped.
- [ ] Confirm original application code copyright ownership and approve a repository license; add complete LICENSE accordingly.
- [ ] Reproduce installation and complete data preparation on a *fresh machine* using instructions, with no private RC1 data shortcut; retest commands.
- [ ] Rerun full Windows dependency-backed suite with no unexpected skips; attach results and actual graphical acceptance evidence.
- [ ] Capture and review real screenshots (optional for executable functionality, desirable for portfolio presentation).
- [ ] Review final repository for files/secrets and obtain explicit user authorization before publishing.

## Scope control

No production algorithm, engineering unit, UI route, feature or scientific value was modified. The public ZIP intentionally will not be directly runnable until legitimate matching data are supplied. Retain the original RC1 ZIP separately as the private development artifact.
