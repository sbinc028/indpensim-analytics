# V0.8 — descriptive process variability and trajectory methods

## Data provenance
- Uses unchanged V0.7 source, canonical batch IDs, raw Parquet observation values, source-row IDs and batch-relative elapsed hours.
- One signal is queried at a time using the existing read-only DuckDB projection/cache; no ingestion or manifest modifications.
- Metadata/units remain the pre-existing verification states. No physical-unit conversions.

## Relative-time phases
For each batch, let `t_min` and `t_max` be its finite observed elapsed-time endpoints. Define `f=(t-t_min)/(t_max-t_min)` where duration is nonzero. Default boundaries are exactly `1/3` and `2/3`; controls accept alternative fractions `0 < a < b < 1`. `f<a` is Early, `a<=f<b` is Middle, `f>=b` is Late. At zero duration all finite-time observations go to Early; other phases are empty. No calendar-time or biological phase assertions.

For each phase: arithmetic mean, min, max, last finite observation ordered by `(batch_elapsed_hours, source_row_id)`, valid sample count, all source-row count assigned to the phase, and `100*n_valid/n_total`. Missing/nonfinite measurement values are excluded. Empty phase statistics and undefined coverage are NaN, not zero. Sampling is not assumed uniform; averages are NOT time-weighted. No imputation.

## Exact-coordinate trajectory envelopes
Source `Time (h)` resets at reconstructed batch boundaries and is preserved exactly in `batch_elapsed_hours`. Inspection of source `data/batches.csv` shows 100 segments, each time coordinate a multiple of 0.2 h (within 1e-7) and no repeated coordinate within a segment. Exact-time matching is therefore supported. Implementation groups **finite** measurements by their original floating-point elapsed-time coordinate, with no rounding, interpolation, filling or new grid. Duplicate time coordinates in a batch are rejected.

The primary batch is excluded from the fleet reference. At each observed reference time the line and optional 10th–90th and 25th–75th bands are descriptive empirical quantiles (`numpy.percentile` default linear method), plus the number of distinct contributing batches. A given coordinate can have as few as one contributing reference batch; those values are **not** statistically stable confidence bounds. Unequal durations produce naturally changing batch counts. Source sample gaps remain in the selected primary trace. Neither line nor band is a specification limit, forecast, validated quality indicator, or SPC control limit. CSV preserves all computed reference points.

## Within-batch variability
For each batch and signal, finite observed values only: arithmetic mean; minimum; maximum; range; sample SD `sqrt(sum((x-mean)^2)/(n-1))` for n>=2; CV `% = 100 * sample_SD/abs(mean)` when mean is finite and nonzero and SD defined; valid sample count and count-based coverage. Observations may be serially correlated and must not be treated as independent batches or process replicates.

## Between-batch variability
Each batch contributes its **one** finite within-batch arithmetic mean. Across those means, calculate median, IQR (`P75-P25`, linear interpolated quantiles), min, max, sample SD, CV when defined, and valid batch count. The within- and between-batch calculations are deliberately separate. Descriptive only; no capability indices, process-control interpretation, or causal claim.

## Precision, missingness and limitations
- Numeric CSV values use `%.17g` formatting, consistent with prior exports; no rounding is applied before calculations.
- All missing/nonfinite signal values ignored; no smoothing, resampling, imputation, inferred dates, inferred process phases or source conversions.
- Fleet time-grid comparability is supported by source grid structure, not by inferred biological synchronization; batch-specific events may occur at different relative times.
- NaN flags undefined statistics and zero-coverage situations; CV is undefined at zero reference mean. Empty phase still appears with valid count zero.
- V0.8 interactive performance and graphical layout require Windows acceptance. Re-rendering percentile bands on dense grids may depend on local browser performance.
