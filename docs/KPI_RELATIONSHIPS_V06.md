# V0.6 — KPI relationships (exploratory)

Status: **PARTIAL**, pending Windows graphical acceptance.

## Inputs and calculations

`src/kpi_relationships.py` consumes the existing, cached `calculate_kpis` fleet dataframe. There is no second ingestion or KPI calculation pipeline. Each `canonical_batch_id` must be unique and non-null. For selected X and Y KPIs, Pandas coerces invalid numerics to missing, removes both NaN and ±infinity, and retains only pairs with *both* values finite. One point represents one surviving batch. The original numeric values are not rounded or converted.

Pearson's *r* uses Pandas `Series.corr(..., method='pearson')`; Spearman's rank *ρ* uses `method='spearman'` (average-rank handling of ties). `n` is the number of pairwise-complete rows, not the number of all source batches. If `n < 2`, either variable is constant, or the library returns a nonfinite coefficient, the affected coefficients are reported as undefined (N/A). Identical X/Y is allowed, explicitly labeled self-comparison, and produces n based on that single KPI's finite values. A nonconstant self-comparison generally returns r=ρ=1; this is not an independent scientific association.

**Interpretation:** Exploratory association only, not causation. No hypothesis tests, confidence intervals, prediction, process limits, or chronological assumptions. Batch IDs are arbitrary identities, not time.

## Charts and interactions

Plotly native markers use `customdata` canonical IDs: muted circle = fleet, diamond = overlay, star = primary, X = inspected (the primary identity takes precedence if primary is also inspected). Hover shows both values, with up to 17 significant digits, and group identity. Native Streamlit point selection uses the existing source-backed `selected_scatter_batch` helper. A native explicit batch selector is available as a fallback where platform click-select is unreliable. No JavaScript hooks or new dependency.

## CSV contract

`paired_export` writes one row per valid pair, preserving `canonical_batch_id` and exact KPI float representations using `%.17g`. It also adds, per unique KPI axis: displayed unit, validation status, original KPI source column, and source table (observations vs batches). If axes are identical, the KPI and its metadata fields are written only once. Unverified units remain labeled unverified; no metadata promotion or source conversion occurs. Unit display is inherited from `kpi_unit` and the existing metadata audit.

## Regression coverage

`tests/test_kpi_relationships.py` checks paired validity, nonfinite exclusion, shuffled batch identities, correlation mathematics (including rank ties), constant/insufficient samples, identical axes, complete-precision CSV, provenance and native chart-ID mapping. Full Windows plot interaction, responsiveness and theme verification remain manual.
