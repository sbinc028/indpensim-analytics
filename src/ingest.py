"""Validated, deterministic IndPenSim CSV -> Parquet ingestion (V0.2)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

import pandas as pd

try:
    from .validate_data import TIME, STATS_ID, STATS_FLAG, audit, reconstruct_batches
except ImportError:
    from validate_data import TIME, STATS_ID, STATS_FLAG, audit, reconstruct_batches

VERSION = '0.2.0'


def sha256(path: Path) -> str:
    """Hash exact file bytes for reproducible input/output provenance."""
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def transform(observations: pd.DataFrame, statistics: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retain original observations and add stable source-row and batch keys."""
    checks = audit(observations, statistics)
    if checks['counts']['FAIL']:
        raise ValueError(f"V0.1 critical validation failed: {[x['check'] for x in checks['findings'] if x['status']=='FAIL']}")
    original = observations.reset_index(drop=True)
    ids = reconstruct_batches(original[TIME])
    if len(original) != len(ids):
        raise ValueError('Source observation count mismatch')
    if statistics[STATS_ID].duplicated().any() or set(ids.unique()) != set(statistics[STATS_ID]):
        raise ValueError('Batch statistics do not align with reconstructed batches')
    if {'canonical_batch_id', 'source_row_id', 'batch_elapsed_hours'} & set(original.columns):
        raise ValueError('Canonical columns conflict with source data')
    output = original.copy()
    output.insert(0, 'source_row_id', pd.RangeIndex(0, len(original), name='source_row_id').to_numpy(dtype='int64'))
    output.insert(1, 'canonical_batch_id', ids.to_numpy(dtype='int64'))
    output.insert(2, 'batch_elapsed_hours', original[TIME].to_numpy(copy=True))
    grp = output.groupby('canonical_batch_id', sort=True, observed=True)
    meta = grp.agg(
        source_row_start=('source_row_id', 'min'),
        source_row_end=('source_row_id', 'max'),
        observation_count=('source_row_id', 'size'),
        elapsed_start_hours=('batch_elapsed_hours', 'first'),
        elapsed_end_hours=('batch_elapsed_hours', 'last'),
    ).reset_index()
    stats = statistics.rename(columns={STATS_ID: 'canonical_batch_id'}).copy()
    meta = meta.merge(stats, how='left', on='canonical_batch_id', validate='one_to_one', sort=False)
    # Batch classification is sourced from statistics, not the ambiguous row-level columns.
    meta.insert(len(meta.columns), 'source_quality_status', 'WARNING: consult V0.1 validation')
    assert len(meta) == ids.nunique() and meta[STATS_FLAG].notna().all()
    return output, meta


def _atomic_parquet(df: pd.DataFrame, dest: Path) -> None:
    """Write a compressed Parquet file then replace destination only on success."""
    with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=f'.{dest.stem}-', suffix='.parquet', delete=False) as temp:
        staging = Path(temp.name)
    try:
        df.to_parquet(staging, engine='pyarrow', compression='zstd', index=False)
        os.replace(staging, dest)
    finally:
        staging.unlink(missing_ok=True)


def _atomic_json(obj: dict, dest: Path) -> None:
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=dest.parent,
                                     prefix=f'.{dest.stem}-', suffix='.json', delete=False) as temp:
        staging = Path(temp.name)
        json.dump(obj, temp, indent=2, sort_keys=True, allow_nan=False)
        temp.write('\n')
    try:
        os.replace(staging, dest)
    finally:
        staging.unlink(missing_ok=True)


def run(batches_path: Path, statistics_path: Path, output_dir: Path) -> dict:
    """Validate, transform and write analytic files plus provenance manifest."""
    started = time.perf_counter()
    # Import early to avoid replacing working outputs when the optional engine is missing.
    import pyarrow  # noqa: F401
    batches_path = Path(batches_path)
    statistics_path = Path(statistics_path)
    output_dir = Path(output_dir)
    raw = pd.read_csv(batches_path)
    stats = pd.read_csv(statistics_path)
    validation = audit(raw, stats)
    if validation['counts']['FAIL']:
        raise ValueError('Critical source validation failures; outputs not written')
    observations, metadata = transform(raw, stats)
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {'observations': output_dir/'observations.parquet', 'batches': output_dir/'batches.parquet'}
    # A staging directory means failure cannot publish a mixed set of newly produced tables.
    with tempfile.TemporaryDirectory(dir=output_dir) as temporary:
        staged = Path(temporary)
        staged_obs, staged_meta = staged/'observations.parquet', staged/'batches.parquet'
        _atomic_parquet(observations, staged_obs)
        _atomic_parquet(metadata, staged_meta)
        source_info = {name: {'filename': p.name, 'sha256': sha256(p), 'rows': n}
                       for name, p, n in [('batches', batches_path, len(raw)),
                                          ('statistics', statistics_path, len(stats))]}
        out_info = {name: {'filename': p.name, 'sha256': sha256(staged/name_with_ext),
                           'rows': rows, 'bytes': (staged/name_with_ext).stat().st_size}
                    for name, p, name_with_ext, rows in [
                        ('observations', outputs['observations'], 'observations.parquet', len(observations)),
                        ('batches', outputs['batches'], 'batches.parquet', len(metadata))]}
        manifest = {
            'transformation_version': VERSION,
            'source': source_info, 'outputs': out_info,
            'validation_counts': validation['counts'],
            'validation_findings': [x for x in validation['findings'] if x['status'] != 'PASS'],
            'canonical_batch_count': len(metadata),
            'reconstruction': '1-based IDs increment on strictly decreasing Time (h); original row order',
            'elapsed_time': 'hours from source, not calendar timestamp',
            'source_data_mutated': False,
        }
        # Commit data files then manifest LAST as the completeness marker.
        for name, p in outputs.items():
            os.replace(staged / p.name, p)
        _atomic_json(manifest, output_dir/'manifest.json')
    print(f"Ingestion: {len(raw)} source -> {len(observations)} observations, "
          f"{len(metadata)} batches; {time.perf_counter()-started:.2f}s -> {output_dir}")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batches', type=Path, required=True)
    parser.add_argument('--statistics', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('output'))
    args = parser.parse_args()
    try:
        run(args.batches, args.statistics, args.output)
        return 0
    except (OSError, ValueError, ImportError) as exc:
        print(f'Ingestion failed: {exc}')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
