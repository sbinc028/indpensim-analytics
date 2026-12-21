# V0.2 data pipeline and provenance

## Run

From project root (Python 3.11+):

```powershell
py -m pip install -e ".[dev]"
py src/validate_data.py --batches data/batches.csv --statistics data/statistics.csv --output docs/validation_summary.json
py src/ingest.py --batches data/batches.csv --statistics data/statistics.csv --output output
py -m pytest -q tests
```

Inputs are never written. The supplied CSV files are 0-based source row sequences. Source order is significant: each drop in `Time (h)` starts a new 1-based `canonical_batch_id`; `batch_elapsed_hours` retains original values and `source_row_id` retains CSV data-row order. Batch statistics are joined using `Batch ref` to canonical ID only after V0.1 confirms a one-to-one match. No reordering of source observations, no transformations to underlying measurements, and no missing-value imputation occur.

Outputs: `observations.parquet`, `batches.parquet` compressed with ZSTD; `manifest.json` with original input SHA-256 hashes, output SHA-256 hashes, counts, source warning findings, transformation version, and reconstruction method. The manifest deliberately excludes runtime, timestamps, and absolute paths so it can be compared across reruns. CLI reports elapsed execution duration, not the manifest.

## Error and verification policy

1. V0.1 FAIL prevents output publication; warning and unverified findings are carried forward rather than "fixed".
2. Stage Parquet writes in a temporary directory, then publish both tables and manifest last.
3. If manifest missing or hashes mismatch, regard the dataset as incomplete, delete generated outputs, and rerun.
4. Re-ingestion replaces outputs, never appends; repeated runs must produce equivalent tables. Manifest hash identity also depends on Parquet-engine version/encoding, so verify value equality across toolchain upgrades.
5. `query.py` uses parameterized filters and validates projected identifiers against the Parquet schema. It uses an ephemeral in-memory DuckDB connection and only issues SELECT/DESCRIBE requests.

## Data limitations

Source header units are provisional; harvested penicillin kg scale and some source column labels remain unverified. Raw rows contain sparse offline values, preserved as nulls. `statistics.csv` provides batch fault labels; the row-level fault reference is a different field. No process KPIs or calibrated alarm limits are implemented in V0.2.

## Verification state

The supplied environment has pandas and pytest, but lacks `pyarrow` and `duckdb`; installation was blocked by network access. The transformation and V0.1 tests ran; Parquet/DuckDB and full end-to-end tests must be executed locally before V0.2 acceptance. See `PROJECT_STATE.md`.
