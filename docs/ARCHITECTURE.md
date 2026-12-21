# V0.2 architecture — analytical data boundary

```mermaid
flowchart TD
  A[Immutable source CSV files] --> B[V0.1 audit]
  B -->|FAIL: stop| X[No outputs published]
  B -->|No critical FAIL| C[Canonical batch and row mapping]
  C --> D[Observations and batch metadata Parquet]
  D --> E[Read-only SELECT DuckDB query functions]
  C --> F[SHA-256 provenance manifest]
  G[Curated variable_metadata.csv] --> E
```

**Modules:** `validate_data.py` owns source checks/batch reconstruction; `ingest.py` owns source-to-analytical transformation and provenance; `query.py` owns narrowly scoped SELECT-only query functions. V0.1 code remains unchanged.

**Tables:** `observations.parquet`: 1 row per CSV measurement, original 37 columns unchanged, plus `source_row_id` (0-based), `canonical_batch_id` (1-based from resets), `batch_elapsed_hours` (verbatim time). `batches.parquet`: one row per batch, source row boundaries, first/last elapsed time, row count, and *all five original stats columns* (except `Batch ref` used as the join key), plus explicitly qualified source-quality note. `data/variable_metadata.csv`: original 42 variables plus three derived fields, all uncertain units flagged unverified.

**Why no server?** Local one-user analytical reads over ~114k measurements do not warrant infrastructure. Parquet is compressed and columnar; DuckDB queries it without managing a database. No frontend, cache, ORM, service, or database migration system.

**Limits:** No calendar timestamps, validated sensor measurement ontology, verified licensing, or certified process units. Original row-level `Batch ID` and `Fault flag` remain intact but must not be used as authoritative labels. Batch-level fault source is `statistics.csv`.

**Recovery:** the manifest is written LAST and represents successful completion. On process crash, delete output files lacking a matching manifest and re-ingest. Because the two output files are replaced individually, a failure between replacements may temporarily leave a mismatched pair; consumers must verify hashes against the manifest before use. Full directory-swap transactionality is explicitly out of scope.

## V0.3 presentation extension

```mermaid
flowchart TD
  A[Streamlit app.py: controls, views, download] --> B[src/historian.py: pure selection/plot/export]
  B --> C[src/query.py: parameterized read-only DuckDB queries]
  C --> D[output/*.parquet: validated analytic data]
  E[data/variable_metadata.csv: curated uncertain semantics] --> B
  F[output/manifest.json: output SHA-256] --> A
```

The existing V0.1 and V0.2 modules are unchanged. `app.py` verifies output hashes before querying and caches verification on file-signature changes. No process KPI calculations or data modification are introduced. See `VISUALIZATION_DESIGN.md` and ADR-003.

## V0.4 analytics addition

`src/analytics.py` is a pure Pandas KPI/coverage/fleet-median layer; `src/query.py:get_analytics_observations` reads only the seven necessary Parquet columns using existing ephemeral DuckDB access. The dashboard adds an Analytics tab and one cached calculation for the full canonical fleet, shared across selections. There are no schema changes, new dependencies or altered source datasets. `data/variable_metadata.csv` stores versioned unit kind/evidence/status, used consistently by historian and analytics. Existing manifest SHA-256 checking remains the load gate.

## V0.6 UI and relationships addendum
The existing Streamlit `app.py` hosts three native tracked tabs sharing `analytics_cache` (single `calculate_kpis` pipeline). `src/interaction.py` retains inspector/session settings and deterministic point-ID mapping; `src/kpi_relationships.py` contains the pairwise-complete KPI association, chart and export helpers without modifying ingestion, historian, storage or KPI formulas. No new database or config persistence. See `UX_V06.md` and `KPI_RELATIONSHIPS_V06.md`.

## V0.9 addendum — shared multivariate analytical pipeline

`src/multivariate.py` is a pure, independently tested layer for feature matrix eligibility, population-z scaling, SVD PCA, Euclidean nearest neighbors, Ward clustering and comparisons. It does not mutate inputs or source storage. `src/multivariate_view.py` owns Plotly/Streamlit visual presentation and delegates numerical work to that pure module. The existing `analytics_cache` KPI results and `get_analytics_observations` query interface are reused; optional observation-projection calls are bounded and cached by selected columns. Legacy analytics/Inspector functions are not refactored. See `MULTIVARIATE_METHODS_V09.md`.
