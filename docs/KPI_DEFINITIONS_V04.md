# V0.4 batch KPI definitions

One record per canonical batch ID, sourced from verified ingested `observations.parquet` and `batches.parquet`. Exactly eleven KPIs:

| Key | Source / definition | Coverage |
|---|---|---|
| `duration_hours` | max − min of valid batch elapsed hours, null with fewer than 2 valid times | finite elapsed / recorded rows |
| `observation_count` | number of batch observation records | recorded / recorded |
| `peak_penicillin` | max finite `Penicillin concentration(P:g/L)` | finite source / recorded rows |
| `final_penicillin` | last finite `Penicillin concentration(P:g/L)` ordered by (elapsed hours, source row ID) | finite source / recorded rows |
| `final_volume` | last finite `Vessel Volume(V:L)` ordered as above | finite source / recorded rows |
| `mean_ph` | unweighted arithmetic mean of finite `pH(pH:pH)` | finite source / recorded rows |
| `mean_temperature` | unweighted arithmetic mean of finite `Temperature(T:K)` | finite source / recorded rows |
| `peak_biomass` | max finite `Offline Biomass concentratio(X_offline:X(g L^{-1}))` | finite source / recorded rows |
| `yield_total` | exact source-reported `Penicllin_yield_total (kg)` | available/not available |
| `harvest_during` | exact source-reported `Penicllin_harvested_during_batch(kg)` | available/not available |
| `harvest_end` | exact source-reported `Penicllin_harvested_end_of_batch (kg)` | available/not available |

The original three statistics' unit labels are **unverified**; do not treat values as kilograms. Nonfinite measurements are missing; no interpolation, smoothing, inferred unit conversions or zero filling. For final-value KPIs, missing elapsed times are ineligible to be selected. Store chosen elapsed time in long-form coverage details. An empty batch has N/A coverage (zero denominator). Source statistics report availability rather than observation coverage. Coverage = valid finite recorded samples / recorded batch samples (sample coverage, **not** temporal coverage).

For every KPI, fleet median = median across **one finite KPI value per batch**, excluding nulls, unweighted by observation count. Delta = selected − median; signed percentage = 100 × delta / abs(median) when median is nonzero. Missing selected or median values return N/A. These are descriptive differences, not product-quality rankings.

KPI CSV export includes canonical batch ID and all eleven original-scale KPI values, nulls blank, up to 17 significant digits. It does not pretend units are validated. Unit metadata, coverage, definitions and source timestamps are displayed separately in the UI.
