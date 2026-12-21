"""Pure batch KPI calculations and batch-level comparisons (no UI or IO)."""
from __future__ import annotations

import numpy as np
import pandas as pd

# Exact source columns; keep spelling and provenance unchanged.
METRICS = {
    'duration_hours': ('Batch duration', 'batch_elapsed_hours', 'duration'),
    'observation_count': ('Observation count', 'source_row_id', 'count'),
    'peak_penicillin': ('Peak penicillin concentration', 'Penicillin concentration(P:g/L)', 'max'),
    'final_penicillin': ('Final penicillin concentration', 'Penicillin concentration(P:g/L)', 'final'),
    'final_volume': ('Final vessel volume', 'Vessel Volume(V:L)', 'final'),
    'mean_ph': ('Mean pH', 'pH(pH:pH)', 'mean'),
    'mean_temperature': ('Mean temperature', 'Temperature(T:K)', 'mean'),
    'peak_biomass': ('Peak offline biomass', 'Offline Biomass concentratio(X_offline:X(g L^{-1}))', 'max'),
    'yield_total': ('Total penicillin yield', 'Penicllin_yield_total (kg)', 'source'),
    'harvest_during': ('Harvested during batch', 'Penicllin_harvested_during_batch(kg)', 'source'),
    'harvest_end': ('Harvested at end', 'Penicllin_harvested_end_of_batch (kg)', 'source'),
}
SIGNALS = tuple(dict.fromkeys(column for _, column, kind in METRICS.values()
                              if kind in ('max', 'final', 'mean')))
TIME = 'batch_elapsed_hours'


def calculate_kpis(observations: pd.DataFrame, batches: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Exactly one KPI row per canonical batch plus long-form coverage/provenance.

    Observation coverage is relative to actual recorded batch rows. Duration uses valid
    elapsed times / rows. Source statistics have availability, not time-series coverage.
    """
    ids = batches['canonical_batch_id']
    if ids.isna().any() or ids.duplicated().any():
        raise ValueError('Missing or duplicate canonical batch IDs')
    if observations['canonical_batch_id'].isna().any() or not set(observations.canonical_batch_id).issubset(set(ids)):
        raise ValueError('Observations contain unknown batch IDs')
    required = {'source_row_id', TIME, 'canonical_batch_id', *SIGNALS}
    missing = required - set(observations)
    if missing:
        raise ValueError(f'Missing observation columns: {sorted(missing)}')
    source_cols = [c for _, c, kind in METRICS.values() if kind == 'source']
    if set(source_cols) - set(batches):
        raise ValueError('Batch statistics missing from canonical metadata')
    if observations.source_row_id.isna().any() or observations.source_row_id.duplicated().any():
        raise ValueError('Source row identifiers missing or duplicated')

    # Stable ordering even when caller gives shuffled records; row ID breaks time ties.
    ordered = observations.sort_values([TIME, 'source_row_id'], kind='stable', na_position='first')
    grouped = {bid: group for bid, group in ordered.groupby('canonical_batch_id', sort=False)}
    rows, details = [], []
    for _, batch in batches.iterrows():
        bid = batch['canonical_batch_id']
        group = grouped.get(bid, observations.iloc[0:0])
        total = len(group)
        result = {'canonical_batch_id': bid}
        for key, (_, col, kind) in METRICS.items():
            if kind == 'source':
                value = batch[col]
                value = value if pd.notna(value) and np.isfinite(float(value)) else np.nan
                valid, eligible = (int(pd.notna(value)), 1)
                coverage = None
                timestamp = None
                availability = bool(valid)
            elif kind == 'count':
                value = total
                valid, eligible = total, total
                coverage = 100.0 if total else None
                timestamp = None
                availability = None
            else:
                series = pd.to_numeric(group[col], errors='coerce') if kind != 'duration' else pd.to_numeric(group[TIME], errors='coerce')
                series = series.replace([np.inf, -np.inf], np.nan)
                valid, eligible = int(series.notna().sum()), total
                coverage = (100.0 * valid / eligible) if eligible else None
                timestamp, availability = None, None
                if kind == 'duration':
                    value = series.max() - series.min() if valid >= 2 else np.nan
                elif kind == 'max':
                    value = series.max() if valid else np.nan
                elif kind == 'mean':
                    value = series.mean() if valid else np.nan
                else:
                    # Final means latest valid measurement with a valid time coordinate.
                    candidates = group.loc[series.notna() & pd.to_numeric(group[TIME], errors='coerce').notna()]
                    if not candidates.empty:
                        chosen = candidates.iloc[-1]
                        value, timestamp = chosen[col], chosen[TIME]
                    else:
                        value = np.nan
            result[key] = value
            details.append({'canonical_batch_id': bid, 'kpi': key, 'source_column': col,
                            'source_table': 'batches' if kind == 'source' else 'observations',
                            'valid_count': valid, 'eligible_count': eligible,
                            'coverage_pct': coverage, 'final_elapsed_hours': timestamp,
                            'source_available': availability})
        rows.append(result)
    return pd.DataFrame(rows), pd.DataFrame(details)


def fleet_comparison(kpis: pd.DataFrame, batch_id: int, key: str) -> dict:
    """Descriptive population median; no positive/negative quality judgement."""
    if key not in METRICS or batch_id not in set(kpis.canonical_batch_id):
        raise ValueError('Unknown KPI or batch')
    values = pd.to_numeric(kpis[key], errors='coerce').replace([np.inf, -np.inf], np.nan)
    population = values.dropna()
    selected = pd.to_numeric(kpis.loc[kpis.canonical_batch_id == batch_id, key], errors='coerce').iloc[0]
    median = float(population.median()) if len(population) else None
    selected = float(selected) if pd.notna(selected) and np.isfinite(selected) else None
    delta = selected - median if selected is not None and median is not None else None
    pct = delta / abs(median) * 100 if delta is not None and median != 0 else None
    return {'selected': selected, 'median': median, 'delta': delta, 'percent_delta': pct,
            'population_count': len(population)}


def export_csv(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False, na_rep='', float_format='%.17g').encode('utf-8')
