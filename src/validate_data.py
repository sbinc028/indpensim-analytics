"""Read-only IndPenSim V0.1 source-data audit. Requires pandas and numpy."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

TIME = 'Time (h)'
STATS_ID = 'Batch ref'
STATS_FLAG = 'Fault ref(0-NoFault 1-Fault)'
ROW_FAULT = 'Fault reference(Fault_ref:Fault ref)'
OFFLINE = ('PAA concentration offline', 'NH_3 concentration off-line',
           'Offline Penicillin concentration', 'Offline Biomass concentratio', 'Viscosity(')


def reconstruct_batches(time: pd.Series) -> pd.Series:
    """Assign consecutive 1-based IDs at strictly decreasing elapsed times."""
    if time.empty or time.isna().any() or not pd.api.types.is_numeric_dtype(time):
        raise ValueError('Time must be nonempty, numeric, and complete')
    return time.diff().lt(0).cumsum().add(1).astype('int64')


def audit(batches: pd.DataFrame, statistics: pd.DataFrame) -> dict:
    """Return deterministic summary; never change the input dataframes."""
    findings: list[dict] = []

    def add(name: str, status: str, detail: str) -> None:
        findings.append({'check': name, 'status': status, 'detail': detail})

    for title, data in [('batches', batches), ('statistics', statistics)]:
        add(f'{title}_nonempty', 'PASS' if not data.empty else 'FAIL', f'{len(data)} rows')
        add(f'{title}_unique_columns', 'PASS' if data.columns.is_unique else 'FAIL',
            f'{len(data.columns)} columns')
    required = {TIME, ROW_FAULT, 'Batch ID', 'Fault flag'}
    sr = {STATS_ID, STATS_FLAG}
    have = required.issubset(batches.columns) and sr.issubset(statistics.columns)
    add('required_columns', 'PASS' if have else 'FAIL',
        f'missing batches={sorted(required-set(batches))}, stats={sorted(sr-set(statistics))}')
    if not have or batches.empty or statistics.empty:
        return {'inventory': {'batches_rows': len(batches), 'statistics_rows': len(statistics)},
                'findings': findings, 'counts': counts(findings)}
    time = batches[TIME]
    if time.isna().any() or not pd.api.types.is_numeric_dtype(time):
        add('elapsed_time_valid', 'FAIL', 'Time contains null or nonnumeric values')
        return {'inventory': {}, 'findings': findings, 'counts': counts(findings)}
    batch = reconstruct_batches(time)
    increments = time.groupby(batch).diff().dropna()
    positive = increments.gt(0).all()
    step = np.isclose(increments.to_numpy(), 0.2, atol=1e-8, rtol=0).all()
    add('elapsed_time_increasing', 'PASS' if positive else 'FAIL', 'Strict increase within batches')
    add('sampling_0p2_h', 'PASS' if step else 'WARNING',
        f'0.2h steps: {int(np.isclose(increments.to_numpy(),.2,atol=1e-8,rtol=0).sum())}/{len(increments)}')
    starts = time.groupby(batch).first()
    add('batch_starts', 'PASS' if np.isclose(starts, .2).all() else 'WARNING',
        f'start times range {starts.min():g}–{starts.max():g} h')
    stats_ids = statistics[STATS_ID]
    valid_ids = (stats_ids.notna().all() and stats_ids.is_unique and
                 set(stats_ids) == set(range(1, batch.nunique()+1)))
    add('batch_stats_alignment', 'PASS' if valid_ids else 'FAIL',
        f'{batch.nunique()} reconstructed, {stats_ids.nunique()} unique statistics IDs')
    add('duplicate_source_rows', 'PASS' if not batches.duplicated().any() else 'WARNING',
        f'{int(batches.duplicated().sum())} duplicates')
    add('duplicate_batch_time', 'PASS' if not pd.MultiIndex.from_arrays([batch,time]).duplicated().any() else 'FAIL',
        f'{int(pd.MultiIndex.from_arrays([batch,time]).duplicated().sum())} duplicates')
    offline = [c for c in batches if c.startswith(OFFLINE)]
    missing = batches.isna().sum()
    add('sparse_offline_measurements', 'WARNING' if offline else 'UNVERIFIED',
        '; '.join(f'{c}: {int(batches[c].notna().sum())} observed' for c in offline))
    add('missing_nonoffline', 'PASS' if not missing.drop(offline).any() else 'WARNING',
        f'{int(missing.drop(offline).sum())} missing values in other columns')
    invalid = sum(int(np.isinf(batches[c].to_numpy(dtype=float)).sum()) for c in batches.select_dtypes(include='number'))
    add('infinite_values', 'PASS' if invalid == 0 else 'FAIL', f'{invalid} infinities')
    flags = statistics[STATS_FLAG]
    valid_flags = flags.isin([0,1]).all()
    add('statistics_fault_binary', 'PASS' if valid_flags else 'FAIL',
        f'counts={flags.value_counts().sort_index().to_dict()}')
    if valid_ids:
        expected = batch.map(statistics.set_index(STATS_ID)[STATS_FLAG])
        row = batches[ROW_FAULT]
        consistent = row.isin([0,1]).all() and not row[expected.eq(0)].ne(0).any() and \
            not row[expected.eq(1)].eq(1).groupby(batch[expected.eq(1)]).sum().eq(0).any()
        add('fault_reference_consistency', 'PASS' if consistent else 'WARNING',
            f'{int(row.eq(1).sum())} flagged observations; row flag is not batch label')
    for c in ('Batch ID', 'Fault flag'):
        add(f'{c}_semantic_validity', 'WARNING' if batches[c].nunique() > 100 else 'UNVERIFIED',
            f'{batches[c].nunique()} unique values; identity/flag meaning unverified')
    neg = {c: int(batches[c].lt(0).sum()) for c in batches.select_dtypes(include='number') if batches[c].lt(0).any()}
    add('negative_readings', 'WARNING' if neg else 'PASS', str(neg))
    total = statistics.columns[3]
    delta = statistics.iloc[:,1]+statistics.iloc[:,2]-statistics.iloc[:,3]
    add('harvest_arithmetic', 'WARNING' if delta.abs().gt(1e-8).any() else 'PASS',
        f'{int(delta.abs().gt(1e-8).sum())} discrepancies; maximum {delta.abs().max():g} reported units')
    add('harvest_unit_verification', 'UNVERIFIED',
        'Reported kg magnitudes require upstream provenance; no conversions applied')
    add('source_semantics', 'UNVERIFIED',
        'Third-party CSV column mapping and provenance must be verified against original data')
    inv = {
        'batches_rows': len(batches), 'batches_columns': len(batches.columns),
        'statistics_rows': len(statistics), 'statistics_columns': len(statistics.columns),
        'reconstructed_batches': int(batch.nunique()),
        'time_resets': int(time.diff().lt(0).sum()),
        'sampling_interval_hours': 0.2 if step else None,
        'missing_by_column': {c: int(v) for c,v in missing.items() if v},
        'data_types': {c: str(t) for c,t in batches.dtypes.items()},
        'columns': list(batches.columns),
        'statistics_columns': list(statistics.columns),
        'source_row_duplicates': int(batches.duplicated().sum()),
        'batch_sizes': {'min': int(batch.value_counts().min()), 'max': int(batch.value_counts().max())},
        'numeric_ranges': {c: {'min': float(batches[c].min()), 'max': float(batches[c].max())}
                           for c in batches.select_dtypes(include='number')},
    }
    return {'inventory': inv, 'findings': findings, 'counts': counts(findings)}


def counts(findings: list[dict]) -> dict:
    return {k: sum(x['status']==k for x in findings) for k in ('PASS','WARNING','FAIL','UNVERIFIED')}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--batches', type=Path, required=True)
    p.add_argument('--statistics', type=Path, required=True)
    p.add_argument('--output', type=Path, default=Path('validation_summary.json'))
    a = p.parse_args()
    result = audit(pd.read_csv(a.batches), pd.read_csv(a.statistics))
    result['files'] = {'batches': str(a.batches), 'statistics': str(a.statistics)}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print('Validation:', result['counts'], f'-> {a.output}')
    return 1 if result['counts']['FAIL'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
