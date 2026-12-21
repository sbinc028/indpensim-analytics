# Dataset validation — V0.1

**Source:** User-supplied preprocessed IndPenSim CSV exports, reportedly converted from the third-party `golden-batch-sentinel-data` Parquet distribution. Source mapping and redistribution license are **not yet verified** against the original IndPenSim publication. No measurements were changed.

## Inventory

- Process records: **113,935 rows × 37 columns**; batch statistics: **100 rows × 5 columns**.
- **100 inferred batches** based on **99 negative elapsed-time resets**; 0.2 h cadence within every batch.
- Batch sizes: **835–1,450** records; batch start at 0.2 h.
- No duplicate complete process records or duplicate `(inferred batch, elapsed time)` pairs.
- Batch-level labels: **90 normal, 10 faulty (91–100)**.
- Five offline measurement columns each contain **2,062 observed values / 113,935 records**, or roughly **98.19% missing**, with **15–26 observations per batch**. This is consistent with sparse laboratory sampling, but sampling semantics are not independently verified.
- Constant features include agitator RPM and ammonia shots; constant process signals should not be dropped without an explicit design decision.

## File integrity (SHA-256)

| Source | Bytes | SHA-256 |
|---|---:|---|
| `batches.csv` | 20,461,991 | `1888420947730d166604453bb206275065fd07476e4fb8a61388dae4c1bcea7a` |
| `statistics.csv` | 3,691 | `98325595f0cdd2d6ee06bff69d293aed738e6614c2d508d862138cc03f43011b` |

## Executed checks

| Check | Result | Evidence |
|---|---|---|
| `batches_nonempty` | **PASS** | 113935 rows |
| `batches_unique_columns` | **PASS** | 37 columns |
| `statistics_nonempty` | **PASS** | 100 rows |
| `statistics_unique_columns` | **PASS** | 5 columns |
| `required_columns` | **PASS** | missing batches=[], stats=[] |
| `elapsed_time_increasing` | **PASS** | Strict increase within batches |
| `sampling_0p2_h` | **PASS** | 0.2h steps: 113835/113835 |
| `batch_starts` | **PASS** | start times range 0.2–0.2 h |
| `batch_stats_alignment` | **PASS** | 100 reconstructed, 100 unique statistics IDs |
| `duplicate_source_rows` | **PASS** | 0 duplicates |
| `duplicate_batch_time` | **PASS** | 0 duplicates |
| `sparse_offline_measurements` | **WARNING** | PAA concentration offline(PAA_offline:PAA (g L^{-1})): 2062 observed; NH_3 concentration off-line(NH3_offline:NH3 (g L^{-1})): 2062 observed; Offline Penicillin concentration(P_offline:P(g L^{-1})): 2062 observed; Offline Biomass concentratio(X_offline:X(g L^{-1})): 2062 observed; Viscosity(Viscosity_offline:centPoise): 2062 observed |
| `missing_nonoffline` | **PASS** | 0 missing values in other columns |
| `infinite_values` | **PASS** | 0 infinities |
| `statistics_fault_binary` | **PASS** | counts={0: 90, 1: 10} |
| `fault_reference_consistency` | **PASS** | 1256 flagged observations; row flag is not batch label |
| `Batch ID_semantic_validity` | **WARNING** | 47361 unique values; identity/flag meaning unverified |
| `Fault flag_semantic_validity` | **WARNING** | 47831 unique values; identity/flag meaning unverified |
| `negative_readings` | **WARNING** | {'Dumped broth flow(Fremoved:L/h)': 6110, 'Oxygen Uptake Rate(OUR:(g min^{-1}))': 1038} |
| `harvest_arithmetic` | **WARNING** | 42 discrepancies; maximum 100 reported units |
| `harvest_unit_verification` | **UNVERIFIED** | Reported kg magnitudes require upstream provenance; no conversions applied |
| `source_semantics` | **UNVERIFIED** | Third-party CSV column mapping and provenance must be verified against original data |

## Engineering interpretation / caveats

1. **Time-based reconstruction is defensible for this exact ordered extract**, not as a universal identifier strategy: sorting, concatenation, or missing resets could change assigned IDs. Compare IDs to statistics and preserve source row order.
2. `Batch ID` (47,361 unique values) and `Fault flag` (47,831) **are not suitable as source truth** for their labels. They look like mismapped data fields in this export; no renaming/correction performed.
3. `Fault reference(Fault_ref:Fault ref)` is binary *at the observation level*, with 1,256 flagged observations confined to batches 91–100. The statistics file provides *batch-level* fault labels. The distinction must remain in future UI.
4. `Batch reference(Batch_ref:Batch ref)` is binary (0/1), not a 1–100 identifier; its semantics are unverified.
5. Negative values: dumped-broth flow has **6,110 values at −4000 L/h**, potentially a signed removal convention; oxygen uptake has **1,038 negative readings**, which require investigation rather than clipping.
6. Harvest statistic `during + end ≠ reported total` in some rows (max absolute discrepancy **100 in reported units**); likely rounding, but not proven. The very large numbers labeled kg make **unit verification essential** before calculating mass yield or productivity.
7. `1- No Raman spec` takes values 1 and 2, inconsistent with reading it as a Boolean. Do not recode without authoritative schema.
8. Validation status means **structural checks pass**; it does not imply physical fidelity, clinical/manufacturing suitability, or verified source semantics.

## Reproduction

```bash
python -m pip install pandas numpy pytest
python src/validate_data.py --batches data/batches.csv --statistics data/statistics.csv --output docs/validation_summary.json
python -m pytest -q tests
```

A critical check returns a nonzero process exit code; warnings and unverified semantics remain visible in JSON. The JSON includes per-column numeric ranges, missing counts, column names, and data types.

## V0.2 recommendations

- Verify source-to-export column mapping and dataset license; retrieve the authoritative variable schema before standardizing names or units.
- Retain raw fields unchanged; create a *separate* canonical batch-id and metadata layer.
- Document whether source order is guaranteed, and establish reproducible input hashes.
- Do not expose suspect harvest totals as physical kg KPIs until resolved.
