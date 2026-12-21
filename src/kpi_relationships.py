"""Exploratory, pairwise-complete KPI associations; batch identity is not time."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.analytics import METRICS
from src.kpi_display import kpi_unit


def paired_observations(kpis: pd.DataFrame, x: str, y: str) -> pd.DataFrame:
    if x not in METRICS or y not in METRICS:
        raise ValueError('Unknown KPI')
    if 'canonical_batch_id' not in kpis or kpis.canonical_batch_id.isna().any() or kpis.canonical_batch_id.duplicated().any():
        raise ValueError('Missing or duplicate canonical batch IDs')
    columns = list(dict.fromkeys(['canonical_batch_id', x, y]))
    result = kpis.loc[:, columns].copy()
    for key in dict.fromkeys([x, y]):
        result[key] = pd.to_numeric(result[key], errors='coerce').replace([np.inf, -np.inf], np.nan)
    return result.dropna(subset=list(dict.fromkeys([x, y]))).reset_index(drop=True)


def correlation_statistics(pairs: pd.DataFrame, x: str, y: str) -> dict:
    """Undefined associations are represented as None rather than misleading zeros."""
    n = len(pairs)
    if n < 2 or pairs[x].nunique() < 2 or pairs[y].nunique() < 2:
        return {'n': n, 'pearson': None, 'spearman': None}
    pearson = pairs[x].corr(pairs[y], method='pearson')
    spearman = pairs[x].corr(pairs[y], method='spearman')
    return {'n': n, 'pearson': float(pearson) if pd.notna(pearson) and np.isfinite(pearson) else None,
            'spearman': float(spearman) if pd.notna(spearman) and np.isfinite(spearman) else None}


def paired_export(pairs: pd.DataFrame, x: str, y: str, metadata: pd.DataFrame) -> bytes:
    """Keep numeric values intact; add source columns and unit-verification facts."""
    output = pairs.copy()
    for key in dict.fromkeys([x, y]):
        source = METRICS[key][1]
        matched = metadata.loc[metadata.source_column == source] if 'source_column' in metadata else pd.DataFrame()
        status = ('DERIVED' if key in ('duration_hours', 'observation_count') else
                  str(matched.iloc[0]['verification_status']) if len(matched) == 1 and 'verification_status' in matched else 'UNVERIFIED')
        output[f'{key}_unit'] = kpi_unit(key, metadata)
        output[f'{key}_unit_validation'] = status
        output[f'{key}_source_column'] = source
        output[f'{key}_source_table'] = 'batches' if METRICS[key][2] == 'source' else 'observations'
    return output.to_csv(index=False, float_format='%.17g').encode('utf-8')


def relationship_chart(pairs: pd.DataFrame, x: str, y: str, metadata: pd.DataFrame,
                       primary: int, inspected: int | None, additional: list[int],
                       settings: dict | None = None) -> go.Figure:
    settings = settings or {}
    size = {'small': 0.8, 'medium': 1.0, 'large': 1.3}.get(settings.get('marker_size'), 1.0)
    ids = pairs.canonical_batch_id.astype(int)
    # Inspected trace last to stay visible; all point identities come from source-backed customdata.
    groups = [('Fleet', ~ids.isin([primary, *(additional or []), inspected]), '#64748b', 'circle', 9),
              ('Overlay', ids.isin(additional or []) & (ids != primary) & (ids != inspected), '#64748b', 'diamond', 12),
              ('Primary', (ids == primary) & (ids != inspected), '#2563eb', 'star', 15),
              ('Inspected', ids == inspected, '#e69f00', 'x', 17)]
    fig = go.Figure()
    for label, mask, color, symbol, base_size in groups:
        if not mask.any():
            continue
        subset = pairs.loc[mask]
        fig.add_trace(go.Scatter(x=subset[x], y=subset[y], mode='markers', name=label,
            marker=dict(size=base_size * size, color=color, symbol=symbol,
                        line=dict(width=1.3, color='#f8fafc')),
            customdata=[[int(b)] for b in subset.canonical_batch_id],
            hovertemplate='Batch %{customdata[0]}<br>X: %{x:.17g}<br>Y: %{y:.17g}<extra>%{fullData.name}</extra>'
            if settings.get('detailed_hover', True) else 'Batch %{customdata[0]}<extra></extra>'))
    fig.update_layout(xaxis_title=f'{METRICS[x][0]} ({kpi_unit(x, metadata)})',
                      yaxis_title=f'{METRICS[y][0]} ({kpi_unit(y, metadata)})',
                      height=340 if settings.get('chart_density') == 'compact' else 420,
                      margin=dict(l=15, r=15, t=20, b=15), legend=dict(orientation='h', y=1.12))
    fig.update_xaxes(showgrid=settings.get('gridlines', True))
    fig.update_yaxes(showgrid=settings.get('gridlines', True))
    return fig
