"""Exploratory, batch-level univariate statistics; no chronology or unit inference."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.analytics import METRICS, export_csv
from src.kpi_display import kpi_unit

STAT_COLUMNS = ('n', 'mean', 'median', 'sd', 'p5', 'p25', 'p75', 'p95', 'iqr', 'cv_pct')


def valid_observations(kpis: pd.DataFrame, key: str) -> pd.DataFrame:
    if key not in METRICS:
        raise ValueError('Unknown KPI')
    if kpis.canonical_batch_id.isna().any() or kpis.canonical_batch_id.duplicated().any():
        raise ValueError('Missing or duplicate batch IDs')
    frame = kpis[['canonical_batch_id', key]].copy()
    frame[key] = pd.to_numeric(frame[key], errors='coerce').replace([np.inf, -np.inf], np.nan)
    return frame.dropna(subset=[key]).reset_index(drop=True)


def unit_status(key: str, metadata: pd.DataFrame) -> str:
    if key in ('duration_hours', 'observation_count'):
        return 'DERIVED'
    source = METRICS[key][1]
    match = metadata.loc[metadata.source_column == source]
    return str(match.iloc[0].verification_status) if len(match) == 1 else 'UNVERIFIED'


def statistical_summary(kpis: pd.DataFrame, key: str, metadata: pd.DataFrame) -> pd.DataFrame:
    values = valid_observations(kpis, key)[key]
    n = len(values)
    mean = float(values.mean()) if n else None
    median = float(values.median()) if n else None
    sd = float(values.std(ddof=1)) if n >= 2 else None
    percentiles = {q: float(values.quantile(q, interpolation='linear')) if n else None
                   for q in (0.05, 0.25, 0.75, 0.95)}
    return pd.DataFrame([{
        'kpi': key, 'kpi_label': METRICS[key][0], 'unit': kpi_unit(key, metadata),
        'unit_validation_status': unit_status(key, metadata),
        'n': n, 'mean': mean, 'median': median, 'sd': sd,
        'p5': percentiles[0.05], 'p25': percentiles[0.25],
        'p75': percentiles[0.75], 'p95': percentiles[0.95],
        'iqr': percentiles[0.75] - percentiles[0.25] if n else None,
        'cv_pct': 100 * sd / abs(mean) if sd is not None and mean != 0 else None,
    }])


def histogram_counts(kpis: pd.DataFrame, key: str) -> tuple[np.ndarray, np.ndarray]:
    values = valid_observations(kpis, key)[key].to_numpy(dtype=float)
    if not len(values):
        return np.array([], dtype=int), np.array([], dtype=float)
    # NumPy auto bin edges (max of Sturges and Freedman–Diaconis); reproducible.
    counts, edges = np.histogram(values, bins='auto')
    assert int(counts.sum()) == len(values)
    return counts, edges


def histogram_chart(kpis: pd.DataFrame, key: str, unit: str) -> go.Figure:
    counts, edges = histogram_counts(kpis, key)
    fig = go.Figure()
    if len(counts):
        fig.add_trace(go.Bar(x=(edges[:-1] + edges[1:]) / 2, y=counts,
                             customdata=np.column_stack([edges[:-1], edges[1:]]),
                             width=np.diff(edges), marker_color='#64748b',
                             hovertemplate='Interval: %{customdata[0]} to %{customdata[1]}<br>Batches: %{y}<extra></extra>'))
    fig.update_layout(height=290, margin=dict(l=15, r=10, t=18, b=15),
                      xaxis_title=unit, yaxis_title='Batch count', showlegend=False, bargap=0)
    return fig


def box_chart(kpis: pd.DataFrame, key: str, unit: str) -> go.Figure:
    valid = valid_observations(kpis, key)
    fig = go.Figure()
    if not valid.empty:
        fig.add_trace(go.Box(y=valid[key], customdata=valid[['canonical_batch_id']],
                             quartilemethod='linear', boxpoints='outliers', name=METRICS[key][0],
                             marker_color='#64748b',
                             hovertemplate='Value: %{y}<br>Batch ID: %{customdata[0]}<extra></extra>'))
    fig.update_layout(height=290, margin=dict(l=15, r=10, t=18, b=15),
                      yaxis_title=unit, showlegend=False)
    return fig


def summary_csv(summary: pd.DataFrame) -> bytes:
    return export_csv(summary)
