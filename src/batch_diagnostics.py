"""V0.7 descriptive batch comparisons and source-preserving process/KPI pairs."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analytics import METRICS
from src.historian import unit_label
from src.kpi_display import kpi_unit
from src.batch_statistics import unit_status
from src.kpi_relationships import correlation_statistics


def comparison_table(kpis: pd.DataFrame, coverage: pd.DataFrame, selected: list[int],
                     metrics: list[str], metadata: pd.DataFrame, primary: int,
                     inspected: int | None = None) -> pd.DataFrame:
    if not 2 <= len(selected) <= 6 or len(selected) != len(set(selected)):
        raise ValueError('Select 2–6 distinct batches')
    if not metrics or set(metrics) - set(METRICS) or len(metrics) != len(set(metrics)):
        raise ValueError('Select valid, distinct KPIs')
    if kpis.canonical_batch_id.isna().any() or kpis.canonical_batch_id.duplicated().any():
        raise ValueError('Invalid KPI batch identities')
    if set(selected) - set(kpis.canonical_batch_id):
        raise ValueError('Unknown comparison batch')
    rows = []
    for bid in selected:
        record = kpis.loc[kpis.canonical_batch_id == bid].iloc[0]
        for metric in metrics:
            population = pd.to_numeric(kpis[metric], errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
            median = float(population.median()) if len(population) else np.nan
            value = pd.to_numeric(pd.Series([record[metric]]), errors='coerce').replace([np.inf, -np.inf], np.nan).iloc[0]
            delta = float(value - median) if pd.notna(value) and np.isfinite(median) else np.nan
            percent = 100 * delta / abs(median) if np.isfinite(delta) and median != 0 else np.nan
            detail = coverage.loc[(coverage.canonical_batch_id == bid) & (coverage.kpi == metric)]
            if len(detail) != 1:
                raise ValueError('Missing/duplicate KPI coverage')
            c = detail.iloc[0]
            unit = kpi_unit(metric, metadata)
            rows.append({'Batch ID': int(bid), 'Role': 'Primary / Inspected' if bid == primary == inspected else
                         'Primary' if bid == primary else 'Inspected' if bid == inspected else 'Comparison',
                         'KPI': metric, 'KPI label': METRICS[metric][0], 'Value': value,
                         'Unit': unit, 'Unit status': unit_status(metric, metadata),
                         'Fleet median': median, 'Difference': delta, 'Difference (%)': percent,
                         'Valid samples': int(c.valid_count), 'Eligible samples': int(c.eligible_count),
                         'Coverage (%)': c.coverage_pct, 'Source column': c.source_column,
                         'Source table': c.source_table})
    return pd.DataFrame(rows)


def rank_batches(kpis: pd.DataFrame, coverage: pd.DataFrame, metric: str, metadata: pd.DataFrame,
                 primary: int, inspected: int | None, ascending: bool) -> pd.DataFrame:
    if metric not in METRICS:
        raise ValueError('Unknown KPI')
    if kpis.canonical_batch_id.isna().any() or kpis.canonical_batch_id.duplicated().any():
        raise ValueError('Invalid batch identities')
    view = kpis[['canonical_batch_id', metric]].copy()
    view[metric] = pd.to_numeric(view[metric], errors='coerce').replace([np.inf, -np.inf], np.nan)
    detail = coverage.loc[coverage.kpi == metric, ['canonical_batch_id', 'valid_count', 'eligible_count', 'coverage_pct']]
    if detail.canonical_batch_id.duplicated().any() or set(detail.canonical_batch_id) != set(view.canonical_batch_id):
        raise ValueError('Invalid KPI coverage')
    view = view.merge(detail, on='canonical_batch_id', validate='one_to_one')
    view = view.sort_values(metric, ascending=ascending, na_position='last', kind='stable')
    view['Role'] = view.canonical_batch_id.map(lambda b: 'Primary / Inspected' if b == primary == inspected else
                                               'Primary' if b == primary else 'Inspected' if b == inspected else '')
    return view.rename(columns={'canonical_batch_id': 'Batch ID', metric: 'KPI value',
                                'valid_count': 'Valid samples', 'eligible_count': 'Eligible samples',
                                'coverage_pct': 'Coverage (%)'}).assign(Unit=kpi_unit(metric, metadata),
                                                                      **{'Unit status': unit_status(metric, metadata)})


def signal_summaries(observations: pd.DataFrame, variable: str, method: str) -> pd.DataFrame:
    """One descriptive signal summary per batch, last finite in source time order."""
    if method not in ('mean', 'min', 'max', 'final'):
        raise ValueError('Invalid summary method')
    required = {'canonical_batch_id', 'source_row_id', 'batch_elapsed_hours', variable}
    if not required.issubset(observations):
        raise ValueError('Missing source columns')
    if observations.source_row_id.isna().any() or observations.source_row_id.duplicated().any():
        raise ValueError('Duplicate/missing source row IDs')
    if observations.canonical_batch_id.isna().any():
        raise ValueError('Missing batch ID')
    rows = []
    for bid, batch in observations.groupby('canonical_batch_id', sort=True):
        values = pd.to_numeric(batch[variable], errors='coerce').replace([np.inf, -np.inf], np.nan)
        finite = values.dropna()
        if method == 'mean':
            value = finite.mean()
        elif method == 'min':
            value = finite.min()
        elif method == 'max':
            value = finite.max()
        else:
            # Observations are source-indexed. Timestamp decides source time order, ID breaks ties.
            time = pd.to_numeric(batch.batch_elapsed_hours, errors='coerce').replace([np.inf, -np.inf], np.nan)
            candidates = batch.loc[values.notna() & time.notna()].copy()
            candidates['_value'] = values.loc[candidates.index]
            candidates['_time'] = time.loc[candidates.index]
            candidates = candidates.sort_values(['_time', 'source_row_id'], kind='stable')
            value = candidates.iloc[-1]['_value'] if len(candidates) else np.nan
        rows.append({'canonical_batch_id': int(bid), 'signal_summary': value,
                     'valid_count': int(len(finite)), 'eligible_count': int(len(batch)),
                     'coverage_pct': 100 * len(finite) / len(batch) if len(batch) else np.nan})
    return pd.DataFrame(rows, columns=['canonical_batch_id', 'signal_summary', 'valid_count', 'eligible_count', 'coverage_pct'])


def process_kpi_pairs(summaries: pd.DataFrame, kpis: pd.DataFrame, metric: str) -> pd.DataFrame:
    if metric not in METRICS:
        raise ValueError('Unknown KPI')
    if summaries.canonical_batch_id.duplicated().any() or kpis.canonical_batch_id.duplicated().any():
        raise ValueError('Duplicate batch identity')
    pairs = summaries.merge(kpis[['canonical_batch_id', metric]], on='canonical_batch_id', validate='one_to_one')
    for name in ('signal_summary', metric):
        pairs[name] = pd.to_numeric(pairs[name], errors='coerce').replace([np.inf, -np.inf], np.nan)
    return pairs.dropna(subset=['signal_summary', metric]).reset_index(drop=True)


def diagnostics_export(pairs: pd.DataFrame, variable: str, method: str, metric: str,
                       metadata: pd.DataFrame) -> bytes:
    record = metadata.loc[metadata.source_column == variable]
    if len(record) != 1:
        raise ValueError('Unknown signal metadata')
    signal = record.iloc[0]
    result = pairs.rename(columns={'canonical_batch_id': 'batch_id', 'signal_summary': 'summary_value',
                                    'valid_count': 'valid_sample_count', 'eligible_count': 'eligible_sample_count',
                                    metric: 'kpi_value'}).copy()
    result['process_variable'] = variable
    result['summary_method'] = method
    result['signal_unit'] = unit_label(signal)
    result['signal_unit_verification'] = signal.verification_status
    result['signal_source_table'] = signal.source_table
    result['kpi_id'] = metric
    result['kpi_unit'] = kpi_unit(metric, metadata)
    result['kpi_unit_verification'] = unit_status(metric, metadata)
    result['kpi_source_column'] = METRICS[metric][1]
    result['kpi_source_table'] = 'batches' if METRICS[metric][2] == 'source' else 'observations'
    return result.to_csv(index=False, float_format='%.17g').encode('utf-8')


def full_precision_csv(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False, na_rep='', float_format='%.17g').encode('utf-8')
