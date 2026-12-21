"""Read-only DuckDB SQL over analytical Parquet files."""
from __future__ import annotations

from pathlib import Path
import re

import pandas as pd


def _connect():
    import duckdb
    return duckdb.connect(database=':memory:', read_only=False)  # ephemeral in-memory connection; SELECT-only queries


def _parquet_path(directory: Path, name: str) -> str:
    path = (Path(directory) / f'{name}.parquet').resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    return path.as_posix()


def list_batches(directory: Path) -> pd.DataFrame:
    """List canonical batches and statuses, ordered by batch ID."""
    with _connect() as db:
        return db.execute('SELECT * FROM read_parquet(?) ORDER BY canonical_batch_id',
                          [_parquet_path(directory, 'batches')]).df()


def get_batch_metadata(directory: Path, batch_id: int) -> pd.DataFrame:
    """Return metadata for exactly one batch (or empty frame)."""
    with _connect() as db:
        return db.execute('SELECT * FROM read_parquet(?) WHERE canonical_batch_id = ?',
                          [_parquet_path(directory, 'batches'), int(batch_id)]).df()


def get_observations(directory: Path, batch_id: int, variables: list[str] | None = None,
                     start_hour: float | None = None, end_hour: float | None = None) -> pd.DataFrame:
    """Query a selected batch and optional source variable columns/time interval."""
    file = _parquet_path(directory, 'observations')
    with _connect() as db:
        cols = [x[0] for x in db.execute('DESCRIBE SELECT * FROM read_parquet(?)', [file]).fetchall()]
        defaults = ['source_row_id', 'canonical_batch_id', 'batch_elapsed_hours']
        chosen = list(dict.fromkeys(defaults + (variables if variables is not None else cols)))
        unknown = set(chosen) - set(cols)
        if unknown:
            raise ValueError(f'Unknown variable(s): {sorted(unknown)}')
        # Identifiers cannot be SQL parameters: validate against the actual Parquet schema, then quote.
        projected = ', '.join('"' + col.replace('"', '""') + '"' for col in chosen)
        sql = f'SELECT {projected} FROM read_parquet(?) WHERE canonical_batch_id = ?'
        params = [file, int(batch_id)]
        if start_hour is not None:
            sql += ' AND batch_elapsed_hours >= ?'
            params.append(float(start_hour))
        if end_hour is not None:
            sql += ' AND batch_elapsed_hours <= ?'
            params.append(float(end_hour))
        return db.execute(sql + ' ORDER BY source_row_id', params).df()


def get_variable_metadata(metadata_path: Path) -> pd.DataFrame:
    """Read versioned, manually curated display metadata (not inferred units)."""
    return pd.read_csv(metadata_path).fillna('')


def get_analytics_observations(directory: Path, signals: list[str]) -> pd.DataFrame:
    """One projected, source-ordered read for batch KPI aggregation."""
    file = _parquet_path(directory, 'observations')
    with _connect() as db:
        available = [x[0] for x in db.execute('DESCRIBE SELECT * FROM read_parquet(?)', [file]).fetchall()]
        requested = list(dict.fromkeys(['source_row_id', 'canonical_batch_id', 'batch_elapsed_hours', *signals]))
        if set(requested) - set(available):
            raise ValueError(f'Unknown analytics columns: {sorted(set(requested) - set(available))}')
        projected = ', '.join('"' + c.replace('"', '""') + '"' for c in requested)
        return db.execute(f'SELECT {projected} FROM read_parquet(?) ORDER BY source_row_id', [file]).df()
