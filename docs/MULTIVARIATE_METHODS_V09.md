# V0.9 multivariate methods — exploratory, not validated monitoring

## Provenance / cohort

The V0.9 feature matrix has one row per canonical batch. KPI columns use the unchanged existing `src.analytics.calculate_kpis` output and its definitions. Optional source-observation summaries (arithmetic mean, minimum, maximum, sample SD) use unweighted finite observations in each batch; no interpolation, time weighting, or change to source. A summary's provenance is recorded as observation signal, source column, summary function, and unit-validation status. Source-reported harvest/yield outcomes are **not default inputs**, and must be explicitly selected if desired. Outcomes are not process sensors. Batch identifiers, source row identifiers, and timestamps cannot be numeric features.

Default features: duration, peak penicillin concentration, final vessel volume, mean pH, mean temperature, peak offline biomass. These are exploratory, scientifically documented summaries, not a validated predictive set. Unit labels come from existing metadata; unverified/provisional labels are not promoted to verified. The original observations and KPI results are not modified.

For the selected features: convert to numeric; treat nonfinite values as missing. Exclude features with no finite values or that are constant (first on available cohort, then on common complete-case cohort). Display exclusions explicitly. On the remaining features use **complete-case batches** only (no imputation). Standardize across the full eligible cohort using `(x - arithmetic_mean) / population_SD`, **ddof=0**. Signal sample SD itself uses **ddof=1**. This full-cohort transformation is descriptive, with no training/test split. All four analytical views reuse this same standardized matrix. Pairwise correlation |r| ≥ 0.95 is flagged but features are **not** silently removed. Exact preprocessing parameters, exclusions, source metadata and original feature values are available in the UI.

## PCA

NumPy SVD of the centered standardized matrix `X = U S Vᵀ`. Components = rows of `Vᵀ`; scores = `U S`. Eigenvalue of PC i = `S_i² / (n-1)`; explained variance fraction = `S_i² / Σ S²`. Output components are limited to `min(n-1, p)`; numerical matrix rank is separately reported. PCA coefficients (“loadings” in this workspace) are orthonormal signed eigenvector coefficients, **not** component scores, correlations, or explained variance. Squared coefficient percentages are `100 * coefficient² / sum(coefficients²)` per component. For a deterministic axis sign, the largest-absolute-magnitude coefficient is chosen positive; degenerate equal-eigenvalue eigenspaces may still have nonunique orientation. A single available PC uses a one-dimensional plot, never a fabricated PC2. No causal or biological meaning is assigned to PCs.

## Similarity

Euclidean distances `sqrt(Σ (z_neighbor,j - z_reference,j)²)` include **all** effective standardized features, not merely PC1/PC2. The reference is removed, and ties sort by canonical batch ID. Heatmap signs mean **neighbor minus reference**. Units of standardized differences are z-score units (dimensionless); original feature values and original unit metadata remain accessible. Distance is not a quality metric.

## Hierarchy

SciPy deterministic `linkage(pdist(X, metric='euclidean'), method='ward', optimal_ordering=True)` after canonical-batch-ID sort. Dendrogram branch heights are Ward merge heights in Euclidean standardized feature space, not ordinary pairwise branch distances. Heatmap leaves follow the same hierarchy. Optional flat assignments use `cut_tree` at exactly the chosen number of groups; group number is exploratory and not a quality/biological label. Cutting groups does not modify the hierarchy. Cluster assignments are exported with canonical IDs.

## Profiles / quality / exports

Selected batch profiles plot feature z-scores in fixed selected-feature order, emphasizing Primary and (when applicable) Inspected. Hover includes original input value, and expander provides exact original values and standardized deltas. Quality heatmap indicates **finite original selected feature** availability separately from excluded features and from the full-row complete-case exclusion. CSV downloads retain unrounded numeric precision and canonical IDs. All charts support native theme; no custom theme CSS or JavaScript.

## Limits

Exploratory cross-sectional descriptions only. No validated batch classification, fault detection, anomaly detection, SPC, causality, predictive modeling, control limits or process optimization. Unit metadata includes unverified/provisional classifications. PCA, clustering, and similarities can vary sharply with selected features, correlated inputs, missingness, and sample cohort. Streamlit/Plotly point selection may differ by installed versions and browser; a native explicit batch selector provides a reliable inspection fallback. Selection may not fire on a regular single click: use Plotly's point-selection interaction. Pinned Inspector content is not overwritten by chart selection; the explicit Inspect action deliberately replaces it.
