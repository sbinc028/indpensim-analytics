# Portfolio publication update — 2026-12-21

**Status: V1.0 portfolio release candidate; final public-visibility approval pending.** User confirmed personal/AI-assisted code ownership. MIT license added with copyright holder Alessandro Montpetit (confirm preferred copyright identifier). Six actual screenshots added. Windows owner-reported end-to-end preparation, ingestion and regression: **105 passed, 0 failed, 15 Pandas compatibility warnings**. Parquet source files SHA-256 match the pinned Hugging Face distribution; raw data remain excluded. Production analytics code unchanged. Final GitHub review and public visibility are user actions.

---

# Portfolio update — 2026-12-21

**V1.0 RELEASE CANDIDATE — PUBLICATION BLOCKED.** User confirmed original personal/AI-assisted application code ownership; MIT LICENSE added with copyright holder Alessandro Montpetit (confirm desired copyright identifier before publication). User-supplied Hugging Face Parquet hashes documented and local hash-gated conversion script added. Exact RC1 CSV numerical equivalence, clean Windows execution, and upstream distribution terms still require verification. No raw data shipped. No production application modules changed.

---

# CURRENT RELEASE STATE — 2026-12-21

**V1.0 RELEASE CANDIDATE — PUBLICATION BLOCKED** (GitHub preparation). Source baseline: uploaded V1.0 RC1 ZIP exclusively. User reports engineering validation and Windows acceptance previously completed, but this build has not independently verified Windows details.

- Authoritative original Mendeley Data DOI `10.17632/pdnjz7zz5x.1` explicitly states **CC BY 4.0**. However, supplied RC1 CSVs were reportedly converted from a third-party Parquet distribution with no verified exact-to-original mapping. Public ZIP excludes `data/batches.csv`, `data/statistics.csv`, and all generated `output/*`; private baseline remains untouched.
- Project source copyright holder and permission to apply MIT are unconfirmed; **no blanket project LICENSE** has been added. See `docs/CODE_LICENSE_DECISION.md`.
- Full private-baseline Linux suite **99 passed, 5 skipped, 0 failed** (DuckDB/PyArrow absent); compilation PASS. No production Python code, numeric algorithms or dependency version ranges changed. Clean-machine acquisition, complete dependency-backed suite and actual screenshot evidence remain pending for publication.
- `pyproject.toml` deliberately remains `1.0.0rc1` until publication blockers clear. All other historical version notes below are archival; earlier PARTIAL labels are not the current package status.
- New docs: `docs/DATA_LICENSE_AND_ATTRIBUTION.md`, `docs/CODE_LICENSE_DECISION.md`, `docs/PORTFOLIO_DEMO.md`, `docs/RELEASE_VERIFICATION_V1.md`; new clean README, gitignore, revised Windows checklist, screenshots instructions.
- Do **not** publish automatically. Suggested tag **`v1.0.0`** only after gates PASS and author approval.

---

## Historical project state (preserved from RC1)

# Project state — IndPenSim Analytics

- **Current version:** V0.8.3 — PARTIAL, pending local Windows acceptance. Historical V0.3.3 status and prior milestones follow.
- **V0.2 accepted on user Windows machine:** 113,935 observations -> 113,935 rows, 100 reconstructed batches, ingestion ~3.18s; 12 passed, 0 skipped, 2 unrelated plugin warnings. The uploaded baseline ZIP still calls itself V0.2 PARTIAL, but local acceptance was independently reported.
- **V0.3 additions:** `app.py` Streamlit historian, `src/historian.py` selection/plotting/export logic, `tests/test_historian.py`, visualization design docs/ADR-003, Streamlit/Plotly dependencies.
- **V0.3 behavior:** batch navigation, metadata, variable multiselect, elapsed-time window, multiple charts, up to 6 batch overlays, sparse sample points, null gaps, manifest integrity verification, CSV and standalone HTML exports, selectable chart theme.
- **Conservatism:** all source-header units marked unverified; no inferred source sensor types, fault analytics, interpolation, transformations, or date estimates.
- **Open:** run full regression suite and Streamlit app locally. Verify UI interactions, chart usability, raw value fidelity and performance before marking PASS. License and raw data semantics remain unverified.
- **Next:** V0.4 batch analytics only after V0.3 acceptance.

## V0.3.1 UI polish (2026-12-20)
- Simplified sidebar variable names; header-derived units and category provenance moved to expandable signal metadata.
- Plot axes display `Unit unverified` unless metadata explicitly verifies a unit. No source metadata was promoted to verified.
- Chart-only light/dark selector now explicitly styles plot/paper backgrounds, font and gridlines. Streamlit application chrome follows the user's own Streamlit theme.
- Chart height reduced from 340 to 280 pixels and margins tightened. Existing queries, batch navigation, exports and underlying data unchanged.
- Automated tests in this environment: 20 passed, 4 skipped (DuckDB/PyArrow unavailable). No UI runtime smoke test here; local graphical confirmation required.
- Next: verify light/dark chart switching, variable/batch persistence, overlay and export on Windows before acceptance.

## V0.3.2 native-theme integration (2026-12-20)
- Removed redundant custom chart theme control; uses `st.context.theme.type` (supported in Streamlit >=1.46) with user's native theme menu.
- Plotly is rendered with `st.plotly_chart(..., theme=None)` to prevent Streamlit's Plotly theme from overriding explicit contrasting light/dark figure styling. Theme toggling should update charts on rerun; verify native menu switching locally.
- Added `.streamlit/config.toml` with light default and blue `#2563eb` accent, while allowing viewer theme preference in the Streamlit menu.
- Shortened only the long `Dissolved oxygen concentration` selector label; full source names remain in signal metadata.
- Retained 280 px charts, batch selection, filtered overlays, source value integrity, exports, DuckDB, Parquet and all V0.1–V0.3.1 logic.
- Verification in build environment: 22 passed, 4 skipped (DuckDB/PyArrow not installed); compileall passed. Streamlit not installed here, so startup and rendered UI could not be verified. Windows full regression and interactive light/dark/export acceptance remain open.

## V0.3.3 theme compatibility fix (2026-12-20)
- Removed local Streamlit theme configuration (including backed-up config) so native System/Light/Dark menu is available.
- Removed hardcoded Plotly template/background/font/grid colors and disabled-theme override; `st.plotly_chart` now uses the native Streamlit Plotly theme.
- Blue data traces, 280px chart height, axes, data queries and exports unchanged. HTML export retains Plotly's own default rendering and may not match Streamlit appearance; it is standalone.
- Browser theme switching, overlays and downloads require local verification before PASS.

## V0.4 — Batch Analytics & Unit Validation (2026-12-20)

- **Version:** V0.4 — **PARTIAL**, pending local Windows dependency-backed regression and graphical acceptance.
- Added eleven descriptive KPIs, source-reported yield/harvest, coverage details, full-fleet median, Analytics tab and CSV export.
- Unit audit recorded for all 45 metadata records, including pH dimensionless display, original-MATLAB-supported physical labels, provisional offline signals, and unresolved aeration/heat/off-gas conflicts. No raw numeric source conversions.
- Source `batches.csv`, `statistics.csv`, Parquet outputs and SHA-256 manifest unchanged; existing historian preserved.
- Local build environment: Pandas/Plotly/Pytest available; DuckDB/PyArrow/Streamlit absent and could not be installed due to network limitations. Full dependency-backed tests and live UI not run here.
- Tests: 30 passed, 4 skipped; compileall passed. Additionally calculated 11 KPIs for all 100 batches directly from bundled CSV (1,100 coverage records) and confirmed source-reported total yield equality across all batches.
- See `docs/KPI_DEFINITIONS_V04.md` and `docs/UNIT_VALIDATION_V04.md`. Follow README Windows acceptance steps before marking PASS.

## V0.4.1 — KPI dashboard usability & formatting (2026-12-20)
- **Version:** V0.4.1 — **PARTIAL**, pending Windows regression and graphical acceptance.
- KPI values and table fields use separated decimal formatting, with per-metric display precision; no scientific notation in table, cards, chart labels, hover, or comparisons. Source numerical values and CSV precision unchanged.
- Added unit-aware KPI column headings, cards and charts with existing metadata; unverified statistics remain explicit.
- Comparison supports 1–4 KPIs in a compact two-column chart grid with independent axes, selected-batch color and median reference.
- KPI table includes numeric sort controls and ID-based row shading with theme-adaptive transparent tints.
- `src/kpi_display.py` presentation helpers and `tests/test_kpi_display.py` added; no analytical-engine or storage changes.
- Build environment: 34 passed, 4 skipped (DuckDB/PyArrow unavailable), compilation passed. Streamlit unavailable; Windows UI checks required.
- Details: `docs/V041_UI_POLISH.md`.

## V0.5 — Statistical Batch Analysis (2026-12-20)
- **Version:** V0.5 — **PARTIAL**, pending local Windows graphical acceptance and dependency-backed regression.
- Based on supplied V0.4.1 ZIP. KPI scatter comparisons replace bars, retain 2×2 selection, fleet median, primary/overlay highlighting and full precision tooltips; padded independent Y-axes do not force zero.
- Exploratory univariate histogram, Plotly linear box plot, Pandas descriptive summary (sample SD, linear quantiles, CV), null-safe `N/A`, full-precision summary CSV, and KPI-unit status preservation added. Existing KPI CSV preserved.
- No source CSV, Parquet, manifest, ingest, KPI definitions, conversion logic, or historian changes. No SPC, chronology inference, or diagnostic claims.
- Local build tests: **40 passed, 4 skipped** (DuckDB/PyArrow dependent tests unavailable). No warning lines emitted by pytest. `compileall` passed. Streamlit, DuckDB and PyArrow unavailable in build environment; native Windows UI unverified.
- Documentation: `docs/STATISTICAL_METHODS_V05.md` and README Windows instructions / acceptance checklist.

## V0.5.1 — Interactive UX & Settings (2026-12-20)
- **Version:** V0.5.1 — **PARTIAL**, Windows graphical verification pending. User reported V0.5 locally accepted as implementation baseline; previous source state was PARTIAL.
- Added native gear settings dialog (session-scoped), right/below/hidden inspector, close/reopen, pin/unpin, and explicit primary batch promotion. Chart point selections use source-backed IDs; explicit fallback selectors handle unsupported chart clicks and histogram bins.
- Added batch/KPI/signal/distribution inspector views, compact KPI scatter polish, improved statistical summary presentation and histogram edge tooltips.
- Existing KPI calculation logic, original exports, raw data, Parquet, manifest, and unit-validation classifications unchanged. Streamlit minimum set to 1.55 for tracked tabs so retain-context preference works; existing user environment 1.68 satisfies this.
- Build tests: 46 passed, 4 skipped (DuckDB/PyArrow unavailable); no pytest warning lines emitted. Compileall passed. Streamlit runtime not installed here; Windows System/Light/Dark, mouse point-selection, layout and downloads not verified.
- See `docs/INTERACTION_SETTINGS_V051.md` for design, native selection limitations and manual acceptance.

## V0.6 — UX Refinement & KPI Relationships (2026-12-20)
- **Version:** V0.6 — **PARTIAL**, user Windows graphical and full environment acceptance pending. Based on user-provided V0.5.1 ZIP, not the separate older state file.
- Three native icon-labeled tabs: Historian, KPIs (existing cards/fleet/KPI export), Analytics (existing univariate statistics + new pairwise-complete KPI relationships). Existing cached `calculate_kpis` reused.
- Inspector Left / Top / Right (Right default), Close/Open and Pin/Unpin preserved. Top KPI view uses compact horizontal metrics; settings normalize obsolete Below/Hidden to Right. Inspected marker is distinct from primary and overlays.
- New pairwise Pearson/Spearman/n, guarded undefined cases, identical-axis handling, ID-based relationship point inspection and full-precision evidence-rich CSV. Association is descriptive, not causal or chronological.
- Retained native Streamlit theme compatibility and existing historian/KPI calculations. Source CSV, variable metadata, Parquet, manifest bytes SHA-256-equal to the uploaded V0.5.1 ZIP.
- Automated build checks: **53 passed, 4 skipped** (DuckDB/PyArrow tests), Python `compileall` passed. Streamlit graphical and Windows tests not performed here.
- Docs: `docs/UX_V06.md`, `docs/KPI_RELATIONSHIPS_V06.md`, `docs/WINDOWS_ACCEPTANCE_V06.md`.

## V0.7 — UX Refinement & Batch Diagnostics (2026-12-20)
- **Status: PARTIAL.** Built from uploaded V0.6 ZIP; Windows graphical and full dependency-backed acceptance pending.
- Prominent native tab navigation with small isolated sticky CSS attempt; Settings in persistent sidebar; Historian-only signal selectors; saved variable selection on tab changes.
- Inspector existing placement/pin/click controls retained; historical native tab selection retained.
- KPI batch comparison for 2–6 unique explicit batches, fleet median, deltas, valid counts, source units/status and precision-preserving CSV.
- Descriptive batch ranking with missing values last, unit provenance, role and CSV.
- Historian uses existing source-time and samples, now primary emphasis and distinct overlay line dashes; export unchanged.
- Exploratory process-to-KPI relationship for mean/min/max/final finite samples, pairwise-complete scatter, Pearson/Spearman, fallback inspect and precision-preserving provenance export.
- Statistical summary collapsed by default; existing KPI relationship charts, settings, source checksum validation and ingestion unchanged.
- This environment: 58 passed, 4 skipped; Python compileall passed. Streamlit/DuckDB/PyArrow unavailable here; no GUI runtime verification.
- Known limitations: sticky native tabs/CSS requires Windows browser verification; source sample coverage is count-based; associations are descriptive only. See docs/WINDOWS_ACCEPTANCE_V07.md.

## V0.8 — Process Variability & Workspace Refinement (2026-12-21)
- **Status: PARTIAL.** Baseline is uploaded V0.7 ZIP; Windows dependency-backed tests and visual/browser acceptance not performed.
- Added isolated `src/process_variability.py` descriptive phase summaries, exact observed-time fleet medians/percentiles and batch counts, and within-/between-batch variability; full-precision exports.
- Original source grid checked: 100 reconstructed batch segments; time grid exact 0.2-hour multiples, with no duplicate elapsed coordinates in any batch. No interpolation or resampling; primary omitted from reference envelope.
- UI: larger tab labels/click targets with sticky CSS attempt (local validation required), compact overlay controls, optional Historian envelope, local Analytics phases and descriptive variability. Existing settings, inspector and source exports preserved.
- Input/output source CSV, curated metadata, Parquet files and manifest unchanged. No new libraries, storage, KPI formulas or validated biological interpretations.
- Build checks: 63 passed, 4 skipped (DuckDB/PyArrow unavailable); Python compilation passed. Streamlit runtime and Windows graphical acceptance unavailable here.
- New docs: `docs/STATISTICAL_METHODS_V08.md`, `docs/UX_V08.md`, `docs/WINDOWS_ACCEPTANCE_V08.md`.

## V0.8.1 — UI/UX Refinement (2026-12-21)
- **Status: PARTIAL**, pending Windows full regression and graphical acceptance. Baseline: supplied V0.8 ZIP (V0.8 Windows test result reported by user: 67 passed, 2 warnings).
- Analytics split into five exclusive workspaces; KPI distributions and both relationship analyses are selectable inside Relationships. Batch Comparison and Ranking relocated from KPIs; full KPI table collapsed.
- Percentage phase boundary controls, clear phase category bars, condensed technical tables, descriptive variability median reference and coordinated marker palette. No changes to formulas, science, metadata, exports, ingestion, or source data.
- Linux environment: **63 passed, 4 skipped**, compilation passed. Streamlit/DuckDB/PyArrow unavailable. See `docs/UX_V081.md`, `docs/WINDOWS_ACCEPTANCE_V081.md`.

## V0.8.2 — Inspector & UX Refinement (2026-12-21)
- **Status: PARTIAL**, Windows/browser graphical acceptance pending. Baseline: uploaded V0.8.1 ZIP; user reported Historian chart click did not inspect, drag panned, native modebar lacked selection tools.
- Historian now has Inspect / Zoom / Pan mode control, inspectable markers on dense traces, native selection toolbar additions, optional compact height, and a reliable source-backed observation picker (no manual source row ID). Exact source mapping retained. Native single-click behavior remains **unverified** until Windows/browser acceptance.
- Inspector starts collapsed if empty, reserves side space only with inspection content, adds signal-level descriptive summaries, and exposes Show Inspector in sidebar after manual close. Existing placement/pin settings retained.
- Added adaptive display-only precision for variability metrics (nonzero small values no longer rendered as zero); no calculation or CSV change. Small sidebar spacing improvements and compact title.
- Verification here: **66 passed, 4 skipped** (DuckDB/PyArrow unavailable), compileall passed. Six source/data/manifest files SHA-256-identical to input ZIP. Streamlit graphical event/theme verification not performed.
- See `docs/UX_V082.md` and `docs/WINDOWS_ACCEPTANCE_V082.md`.

## V0.8.3 — Inspector & Workspace UX Refinement (2026-12-21)
- **Status: PARTIAL** — Windows graphical and dependency-backed acceptance pending. Based solely on uploaded V0.8.2 ZIP.
- Source-backed Historian interval Inspector, optional full-batch comparator, source-provenance panel and native box bounds when supplied; bounded slider fallback where native events lack rectangle geometry. Removed manual observation/signal-summary pickers.
- KPI no-dim marker styling, cross-chart inspected selection synchronization, Primary-vs-Inspected inspector; compact comparison, horizontal ranking visualization, category-distinct phases, and variability distribution selector.
- Pure interval unit tests added. Linux environment: **71 passed, 4 skipped** (DuckDB/PyArrow unavailable); compileall passed. Streamlit unavailable; Windows/browser acceptance pending.
- Original source CSV, Parquet and manifest checksums preserved. No new dependencies. See `docs/UX_V083.md` and `docs/WINDOWS_ACCEPTANCE_V083.md`.

## V0.9 — Visual Multivariate Analytics & Batch Similarity (2026-12-21)
- **Status: PARTIAL**, pending Windows full dependency-backed regression and browser acceptance. Sole baseline: supplied V0.8.3 ZIP, which the user reported Windows-accepted.
- Added sixth Analytics subview, leaving three primary tabs and five previous subviews intact. Shared complete-case, full-cohort standardized batch-feature matrix; source-outcome opt-in, provenance, unit status, missingness, exclusion and high-correlation warnings.
- SVD PCA, explained variance, signed coefficients/contribution, full standardized-space nearest-neighbor distances/difference heatmap, SciPy Ward dendrogram/heatmap/flat-group assignment, standardized batch profiles, original values, feature coverage and full-precision exports.
- Targeted pure-module tests and original regression suite: **83 passed, 4 skipped** in this Linux environment. `compileall` passed. Four skips are DuckDB/PyArrow-dependent. Streamlit runtime unavailable, so Windows browser interactions and graphics are not verified.
- Added SciPy dependency (for Ward linkage/dendrogram); source data, Parquet and manifest left byte-identical. No new validated KPI, predictive work, anomaly detection, SPC or process optimization. See `docs/MULTIVARIATE_METHODS_V09.md`, `docs/WINDOWS_ACCEPTANCE_V09.md`.

## V0.10 — Consolidated usability / clustering correction (2026-12-21)
- **Status: PARTIAL.** Sole baseline: uploaded V0.9 ZIP, regardless of older project-context state files.
- Clustering uses numeric leaf indices on dendrogram and heatmap; original standardized matrix and Ward method untouched. Added pure plot-helper regression coverage for 2, 7, and 100 batches, aligned ordering, labels, feature values, primary/inspected IDs and invalid requests.
- Compact multivariate figures, readable feature labels, PC1/PC2 variance summary, numeric similarity distance text, cluster group counts, short scientific guidance and compact complete-coverage summary. Native themes unchanged.
- Existing Historian, KPI and Inspector modules, calculated KPI definitions, Parquet/CSV/manifest, original source values and existing exports unchanged. No new dependencies or scientific models.
- Linux automated checks: **88 passed, 4 skipped** (DuckDB/PyArrow unavailable); compilation passed. Streamlit runtime absent; Windows/GUI acceptance pending. See `docs/UX_V010.md` and `docs/WINDOWS_ACCEPTANCE_V010.md`.
- Release scoped to verified code changes; comprehensive all-surface visual polish and full interaction acceptance remain outstanding rather than claiming complete feature acceptance.

## V1.0 RC1 — Independent engineering validation (2026-12-21)
- **Status: PARTIAL**, pending Windows dependency-backed regression and interactive/browser acceptance. Baseline: supplied V0.10 ZIP only.
- Added original-CSV full-fleet independent references (1,100 KPI values), NumPy covariance PCA, full 100×100 Euclidean distances, Ward linkage/co-membership validation, metadata integrity checks, plot value alignment, and synthetic edge cases.
- Source CSV, metadata, Parquet files and manifest preserved unchanged. No production analytics/UI/caching code changes or new dependencies. Package version 1.0.0rc1.
- Linux: **99 passed, 5 skipped**, compilation passed. Four prior optional data dependencies and new Parquet decoded-content test require Windows dependency-backed execution. Streamlit/UI/cache browser behavior not verified.
- Measurements: `docs/PERFORMANCE_RC1.json`; methodology/results/limits: `docs/ENGINEERING_VALIDATION_RC1.md`.
- Next: `docs/WINDOWS_ACCEPTANCE_RC1.md` then V1.0 FINAL only when all critical gates PASS.
