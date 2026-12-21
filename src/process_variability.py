"""V0.8 descriptive phase, within/between-batch, and exact-time fleet summaries.

No interpolation, time weighting, imputation or scientific phase inference.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

KEYS = ('canonical_batch_id', 'batch_elapsed_hours', 'source_row_id')


def _finite(frame: pd.DataFrame, signal: str) -> pd.DataFrame:
    if signal not in frame or not set(KEYS).issubset(frame.columns):
        raise ValueError('Missing signal or canonical observation columns')
    out = frame.loc[:, [*KEYS, signal]].copy()
    out[signal] = pd.to_numeric(out[signal], errors='coerce')
    return out.loc[np.isfinite(out[signal]) & np.isfinite(out.batch_elapsed_hours)].copy()


def _cv(mean: float, sd: float) -> float:
    return float(sd / abs(mean) * 100) if np.isfinite(mean) and mean != 0 and np.isfinite(sd) else np.nan


def _summary(values: pd.Series) -> dict:
    a = np.asarray(values, dtype=float)
    a = a[np.isfinite(a)]
    n = len(a)
    avg = float(np.mean(a)) if n else np.nan
    sd = float(np.std(a, ddof=1)) if n > 1 else np.nan
    return dict(mean=avg, minimum=float(np.min(a)) if n else np.nan,
                maximum=float(np.max(a)) if n else np.nan,
                range=float(np.ptp(a)) if n else np.nan, sample_sd=sd,
                cv_pct=_cv(avg, sd), valid_count=n)


def phase_summaries(frame: pd.DataFrame, signal: str, boundaries=(1 / 3, 2 / 3)) -> pd.DataFrame:
    """Phases divide each observed batch extent; boundaries belong to later phase.

    Coverage denominator is ALL source rows assigned to the corresponding phase.
    """
    a, b = boundaries
    if not (0 < a < b < 1):
        raise ValueError('Require 0 < early boundary < late boundary < 1')
    if not set(KEYS).issubset(frame.columns) or signal not in frame:
        raise ValueError('Missing observation fields')
    rows = []
    for bid, group in frame.groupby('canonical_batch_id', sort=True):
        times = pd.to_numeric(group.batch_elapsed_hours, errors='coerce')
        finite_times = times[np.isfinite(times)]
        if finite_times.empty:
            continue
        low, high = float(finite_times.min()), float(finite_times.max())
        duration = high - low
        fractions = (times - low) / duration if duration > 0 else pd.Series(0.0, index=group.index)
        labels = np.where(fractions < a, 'Early', np.where(fractions < b, 'Middle', 'Late'))
        values = pd.to_numeric(group[signal], errors='coerce')
        for phase in ('Early', 'Middle', 'Late'):
            mask = (labels == phase) & np.isfinite(times)
            part = group.loc[mask].copy()
            observed = values.loc[part.index]
            valid = part.loc[np.isfinite(observed)].sort_values(['batch_elapsed_hours', 'source_row_id'])
            numbers = pd.to_numeric(valid[signal], errors='coerce')
            n = len(numbers)
            rows.append({'canonical_batch_id': int(bid), 'phase': phase,
                         'boundary_early_fraction': a, 'boundary_late_fraction': b,
                         'elapsed_start_hours': low, 'elapsed_end_hours': high,
                         'mean': float(numbers.mean()) if n else np.nan,
                         'minimum': float(numbers.min()) if n else np.nan,
                         'maximum': float(numbers.max()) if n else np.nan,
                         'final': float(numbers.iloc[-1]) if n else np.nan,
                         'valid_count': n, 'total_observations': len(part),
                         'coverage_pct': n / len(part) * 100 if len(part) else np.nan})
    return pd.DataFrame(rows)


def within_batch(frame: pd.DataFrame, signal: str) -> pd.DataFrame:
    rows = []
    for bid, group in frame.groupby('canonical_batch_id', sort=True):
        row = _summary(pd.to_numeric(group[signal], errors='coerce'))
        row.update(canonical_batch_id=int(bid), total_observations=len(group),
                   coverage_pct=row['valid_count'] / len(group) * 100 if len(group) else np.nan)
        rows.append(row)
    return pd.DataFrame(rows)


def between_batch(within: pd.DataFrame, column: str = 'mean') -> dict:
    """Each batch contributes at most one finite summary; no pseudo-replication."""
    if column not in within:
        raise ValueError('Unknown batch summary')
    values = pd.to_numeric(within[column], errors='coerce')
    a = values[np.isfinite(values)]
    stats = _summary(a)
    return {**stats, 'median': float(a.median()) if len(a) else np.nan,
            'iqr': float(a.quantile(.75) - a.quantile(.25)) if len(a) else np.nan,
            'valid_batch_count': len(a)}


def exact_time_envelope(frame: pd.DataFrame, signal: str, excluded_batch: int | None = None) -> pd.DataFrame:
    """Exact elapsed-time matching only; no grid construction or interpolation.

    Duplicate timestamps within any batch are rejected rather than counted as replicates.
    """
    valid = _finite(frame, signal)
    if excluded_batch is not None:
        valid = valid.loc[valid.canonical_batch_id != excluded_batch]
    if valid.duplicated(['canonical_batch_id', 'batch_elapsed_hours']).any():
        raise ValueError('Duplicate elapsed time within a batch; cannot construct fleet envelope')
    records = []
    for time, subset in valid.groupby('batch_elapsed_hours', sort=True):
        vals = subset[signal].to_numpy(dtype=float)
        records.append({'batch_elapsed_hours': float(time), 'batch_count': len(vals),
                        'median': float(np.median(vals)),
                        'p10': float(np.percentile(vals, 10)), 'p25': float(np.percentile(vals, 25)),
                        'p75': float(np.percentile(vals, 75)), 'p90': float(np.percentile(vals, 90))})
    return pd.DataFrame(records, columns=['batch_elapsed_hours', 'batch_count', 'median', 'p10', 'p25', 'p75', 'p90'])


def full_precision_csv(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False, na_rep='', float_format='%.17g').encode('utf-8')
