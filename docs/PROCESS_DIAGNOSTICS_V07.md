# V0.7 — Batch comparison and exploratory diagnostics

## Batch comparison

2–6 distinct user-selected canonical batch IDs; selection independent of Primary. Existing KPI values and coverage are reused. Fleet medians calculated over all finite batch KPI observations, not only chosen batches. Difference = value − median; percent difference = 100 × difference / abs(median), undefined if median zero or unavailable. No good/bad semantics. KPI unit and validation status sourced from existing metadata/derived rule. CSV uses 17 significant digits for floating values and retains identifiers and source columns.

## Ranking

Existing KPI selected; ascending or descending numeric order with missing and nonfinite last. Primary/Inspected roles, counts/coverage, units and unit status retained. Batch ID is not chronological.

## Process signal summaries

Selected source observation signal, per canonical batch. Nonfinite samples excluded for mean/min/max; final chooses latest finite observation by batch elapsed time (source row ID breaks ties). Final requires a finite time coordinate. Coverage = finite sample count / source observation count; not a sample-frequency estimate or time-weighted average. No imputation/interpolation/resampling.

## Process-to-KPI

One summary and existing KPI per batch; nonfinite pairs excluded. Pearson r, Spearman rho and paired n reuse V0.6 correlation utility. Undefined if fewer than two pairs or a constant variable. Scatter supports inspector selection and explicit batch fallback. Export includes batch, source signal, method, summary value, sample counts and coverage, KPI identity/value and existing unit validation/source provenance. Exploratory associations are not causal findings.

## Data integrity

No modifications to ingestion, source CSV, stored Parquet, source signal metadata or manifest. KPI definitions unmodified. Existing settings and chart exports retained.
