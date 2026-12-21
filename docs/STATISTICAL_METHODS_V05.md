# V0.5 — Exploratory statistical batch analysis

**Scope:** univariate batch KPI distributions; simulation, not evidence of process capability or manufacturing chronology. A batch contributes at most one finite numeric KPI value. NaN, null, infinite, and non-numeric observations are excluded, never imputed. The valid sample count `n` is KPI-specific.

## Calculations

Statistics use Pandas on valid batch-level KPI values. Mean: arithmetic average; median: 50th percentile; sample SD: `Series.std(ddof=1)`, undefined for `n < 2`; P5/P25/P75/P95: `Series.quantile(q, interpolation='linear')`; IQR: P75 − P25; CV (%): `100 × SD / abs(mean)`, undefined when mean is zero or SD undefined. Undefined results are `N/A` in the display and blank in CSV. All-null distributions show no chart bars or boxes.

## Plots

Histogram: NumPy `histogram(bins='auto')` (maximum of Sturges and Freedman–Diaconis estimates), deterministic for identical input; one valid value counted in exactly one bin, including rightmost edge. No normalization: Y-axis is batch count. Constant-value inputs are handled by NumPy's automatic edge expansion.

Box plot: Plotly `go.Box(quartilemethod='linear', boxpoints='outliers')`. Plotly's linear quartiles interpolate between ordered observations at fractional indices corresponding to `(n−1) × p`; box middle shows median, box edges show Q1 and Q3. Whiskers extend to the most extreme **observed** values within 1.5 × IQR of the box edges; values beyond whiskers are plotted as outliers. For degenerate or small samples, whiskers/boxes can overlap. Neither chart indicates SPC control limits. Plotly chart rendering is not independently verified on Windows.

Scatter: one categorical identity per canonical batch ID, plotted in supplied fleet order, NOT validated chronological order. Primary blue, additional selected green, other fleet points neutral. Fleet median uses all valid batch KPI values, regardless of selection. Y-axis includes the fleet median with 8% observed-range padding (or safe constant-value padding), without forcing zero. Individual KPI axes are independent. Tooltips include batch ID, original KPI value, unit, fleet median, and absolute difference from median. Undefined comparison percentages are displayed as N/A.

## Unit/provenance rules

Original V0.4 unit metadata is preserved. Only verified labels are used as physical units. Unverified labels remain `Unit unverified`. Derived duration and count are marked `DERIVED` in the statistics export. No conversions, quality judgement, chronology assumptions, hypothesis testing, SPC or capability analysis.

## Export

The existing full-fleet KPI CSV remains available and unrounded. Statistical-summary CSV includes KPI key/name, unit, unit-validation status, valid count and all statistics. It uses `%.17g` floating serialization to retain available IEEE-754 precision; display rounding applies only to the Streamlit table.
