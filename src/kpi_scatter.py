"""Batch-to-KPI scatter comparison (ID is categorical identity, not time)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.analytics import METRICS, fleet_comparison
from src.kpi_display import DECIMALS, hover_text


def scatter_chart(kpis: pd.DataFrame, key: str, primary: int,
                  additional: list[int], unit: str, settings: dict | None = None,
                  inspected: int | None = None) -> go.Figure:
    settings = settings or {}
    size_factor = {'small': 0.8, 'medium': 1.0, 'large': 1.3}.get(settings.get('marker_size'), 1.0)
    comparison = fleet_comparison(kpis, primary, key)
    values = pd.to_numeric(kpis[key], errors='coerce').replace([np.inf, -np.inf], np.nan)
    fig = go.Figure()
    ids = kpis.canonical_batch_id.astype(int)
    for name, mask, color, size in (
        ('Other batches', ~ids.isin([primary, *additional, inspected]), 'rgba(100,116,139,0.85)', 9),
        ('Additional selection', ids.isin(additional) & (ids != primary) & (ids != inspected), '#64748b', 10),
        ('Primary batch', ids == primary, '#2563eb', 12),
        ('Inspected batch', (ids == inspected) & (ids != primary), '#e69f00', 14),
    ):
        if not mask.any():
            continue
        texts = [hover_text(bid, val, key, unit, comparison['median'])
                 for bid, val in zip(ids[mask], values[mask])]
        fig.add_trace(go.Scatter(x=ids[mask], y=values[mask], mode='markers', name=name,
                                 marker=dict(color=color, size=size * size_factor, symbol='star' if name == 'Primary batch' else ('diamond' if name == 'Additional selection' else ('x' if name == 'Inspected batch' else 'circle')),
                                             line=dict(color='#ffffff', width=1.5 if name != 'Other batches' else 0.8)),
                                 selected=dict(marker=dict(opacity=1)),
                                 unselected=dict(marker=dict(opacity=1)),
                                 customdata=[[int(v)] for v in ids[mask]], text=texts,
                                 hovertemplate='%{text}<extra></extra>'))
    median = comparison['median']
    if median is not None and settings.get('fleet_median', True):
        fig.add_hline(y=median, line_dash='dash', line_color='#0D9488',
                      annotation_text='Fleet median', annotation_position='top left')
    finite = values.dropna().to_numpy(dtype=float)
    if median is not None:
        finite = np.append(finite, median)
    if len(finite):
        low, high = float(finite.min()), float(finite.max())
        pad = (high - low) * 0.08 if high != low else max(abs(low) * 0.08, 0.5)
        fig.update_yaxes(range=[low - pad, high + pad])
    fig.update_layout(height=235 if settings.get('chart_density') == 'compact' else 300, margin=dict(l=15, r=10, t=24, b=12),
                      xaxis_title='Batch ID (not chronological)', yaxis_title=unit,
                      showlegend=False)
    fig.update_xaxes(showgrid=settings.get('gridlines', True))
    fig.update_yaxes(showgrid=settings.get('gridlines', True))
    if not settings.get('detailed_hover', True):
        fig.update_traces(hovertemplate='Batch %{customdata[0]}<br>Value: %{y}<extra></extra>')
    fig.update_yaxes(tickformat=f',.{min(DECIMALS[key], 2)}f', exponentformat='none', showexponent='none')
    return fig
