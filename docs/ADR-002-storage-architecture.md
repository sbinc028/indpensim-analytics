# ADR-002 — Columnar storage and query engine

**Status:** Accepted provisionally for V0.2; runtime verification pending.

## Context

The project needs reproducible, selective reads from 113,935 process observations and 100 batches, without a continuously operating server. Source CSVs must remain immutable. The design should be understandable and portable for portfolio reviewers.

## Options considered

| Option | Advantages | Costs |
|---|---|---|
| Original CSV + pandas | simplest, no conversion | repeated parsing, poor selective column reads |
| SQLite | portable SQL, durable single file | row-oriented; schema/ingestion overhead for this read-mostly use |
| Parquet + DuckDB | compressed columnar storage, SQL query/filter, no server | two extra packages; conversion and provenance required |

## Decision

Use source CSVs as immutable records, Parquet for derived analytical tables, and an ephemeral DuckDB connection for read-only querying. No persistent DuckDB database, API, or hosting dependency. Variable metadata stays in a version-controlled CSV.

## Consequences

Low operational complexity and easy reproducibility; requires local packages `pyarrow` and `duckdb`. Query reads are not transactional across the two Parquet replacements; applications must verify `manifest.json` file hashes before relying on outputs. Confirm correctness/performance empirically on Windows during V0.2 acceptance.
