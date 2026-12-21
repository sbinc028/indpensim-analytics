# IndPenSim Analytics V1.0 RC1 — Engineering validation evidence

**Release: RC1 PARTIAL.** Baseline: user-provided V0.10 ZIP. Date: 2026-12-21.

## Independent verification and evidence

Automated full-fleet tests: `tests/test_rc1_independent.py`, alongside the unchanged V0.10 test suite. The validation independently reconstructs boundaries from the original source `Time (h)` sequence and builds reference KPI calculations directly from original source CSV groups; it does not use production `calculate_kpis` to compute expected KPI values. Production `transform` is used to obtain the application-side observations and metadata being compared, with the original CSV source values separately checked against those outputs.

| Area | Reference | Scope | Result |
|---|---|---|---|
| All 11 KPIs | Separate NumPy per-batch calculations on original CSV, using documented final-value time ordering | 100 batches × 11 = **1,100 values** plus coverage counts | PASS |
| Batch reconstruction | Source time discontinuities from vectorized adjacent comparisons | 113,935 observations / 100 batches | PASS |
| Input and output integrity | Independent hashlib of file bytes; source values vs transformed observation columns | 2 source CSV + 2 Parquet SHA-256; original source records | PASS |
| Standardization | Separate NumPy means and population SD (ddof=0) | Default six selected features / 100 batches | PASS |
| PCA | Covariance matrix eigen decomposition (`numpy.linalg.eigh`) vs production SVD; score reconstruction; component projection accounting for sign | Default six features / all eligible 100 batches | PASS |
| Similarity | NumPy broadcast Euclidean norm matrix | 100×100 matrix; sorted neighbors for every batch | PASS |
| Ward clustering | SciPy Ward over observation vectors (rather than application's condensed-distance input), cophenetic distances and pairwise group co-membership | 100 batches; group counts 1,2,3,5,10,100 | PASS |
| Visualization values | Heatmap exact value matrix and matching dendrogram labels | 100 batches; Primary and Inspected labels | PASS (construction, not browser) |
| Synthetic robustness | Analytically known scores/distances; missing/nonfinite; constants; duplicate identities; nonexistent IDs; empty selections; small cohorts; irregular time; identical profiles; extreme finite values; export roundtrip | Deterministic fixtures | PASS for implemented cases |
| Scientific metadata | Distinct source IDs; valid status vocabularies; physical unverified unit-display restrictions | 45 metadata rows | PASS |
| Parquet contents vs transformed originals | `pandas.read_parquet` / `pyarrow` | Whole original tables | **SKIPPED** here; dependency unavailable |

### Error tolerances

KPI reference: absolute 1e-8 or relative 1e-10; PCA eigenvalues: relative 1e-8 and absolute 1e-11; PCA vector projectors 1e-7; Euclidean distances 1e-10; Ward linkage/cophenetic differences 1e-8 to 1e-9. Floating-point comparisons use the relevant tolerance for each method, not rounded displayed values. For PCA signs, compare orthogonal projectors; for clustering, compare cophenetic distances and co-membership rather than numeric cluster label identities. These tolerances are numerical agreement checks, **not process or metrological uncertainty claims**.

### Scientific interpretation and limitations

- PCA, similarity and clustering are **exploratory**, not predictive monitoring, causal analysis, biological process equivalence or quality classification.
- Full-fleet reference validations use the established **six default multivariate features**, not every combinatorial signal/feature subset.
- Current metadata counts: **21 VERIFIED, 10 PROVISIONAL, 14 UNVERIFIED**. Provisional physical unit displays are source-evidence qualified, not promoted to verified. Nonphysical categorical IDs can have identifier display labels. Raw metadata unchanged.
- Baseline manifest retains existing audit warnings (including source harvest arithmetic and unresolved provenance). Hash confirmation does not independently establish unit truth or external scientific authenticity.
- Empty/invalid view interactions and caching were not visually exercised. Existing functional tests still run, but Windows interaction acceptance remains outstanding.
- Reading Parquet and equality checking source vs output column values requires PyArrow in the local Windows regression environment; SHA-256 of Parquet bytes **passed here**, but its decoded contents were not inspected here.
- This RC1 did **not** establish an exhaustive independent audit of every legacy descriptive workflow beyond the 11 KPIs and existing multivariate methods; original legacy regression tests are retained.

## Regression and performance

- Linux Python 3.13.5 environment. Full suite: **99 passed, 5 skipped**. Four prior skips plus one newly added Parquet content comparison require optional installed data engines. **0 failed**. Compilation PASS.
- Pure-function benchmark measurements: `docs/PERFORMANCE_RC1.json`, reproducible by `PYTHONPATH=. python scripts/benchmark_rc1.py` from project root. Each metric is the median of three runs, and individual measurements are retained; these are not browser timings.
- The benchmark is on V0.10 calculation functions, because no production analytics code was changed. A separate matching historic V0.10 benchmark is unavailable; therefore a quantitative speed improvement/regression comparison is **not claimed**.
- The Streamlit cache and full interactive application cannot be measured here because Streamlit, DuckDB and PyArrow were unavailable. This is a **local Windows acceptance blocker**, not evidence that caching is correct.

## Change register

- No numerical calculation, data, UI, analytics methodology, or caching code changed.
- Added full-fleet independent validation tests, synthetic edge tests, a repeatable pure-function benchmark, an evidence report, RC1 checklist and demo plan.
- Updated package version and release documentation.
- No new dependencies.

## Outstanding V1.0 FINAL gates

1. Windows `py -m pytest -q`: no unexpected failures/skips, including decoded Parquet/source fidelity check.
2. Verify all three primary tabs, all Analytics subviews, Inspector, Settings, exports and native theme switching.
3. Validate native Streamlit cached reruns and observed interactive latency, noting machine specifications and any repeatability conditions.
4. Capture actual screenshots and run the planned demonstration; confirm user-facing labels and provenance caveats.
5. Record reproducible PASS/FAIL decisions before declaring FINAL.
