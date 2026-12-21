"""Pure historian selection, plotting, metadata and CSV logic; Streamlit-free."""
from __future__ import annotations

from io import StringIO
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

try:
    from .query import get_observations, get_variable_metadata, list_batches
except ImportError:
    from query import get_observations, get_variable_metadata, list_batches

MAX_OVERLAY_BATCHES = 6
DEFAULT_VARIABLES = ('pH(pH:pH)', 'Dissolved oxygen concentration(DO2:mg/L)', 'Temperature(T:K)')
COLORS = ('#2563eb', '#e07a28', '#168a78', '#a24bca', '#d34c64', '#737f14')
CANONICAL = ('source_row_id', 'canonical_batch_id', 'batch_elapsed_hours')


def observation_variables(metadata: pd.DataFrame) -> pd.DataFrame:
    """Select source observation signals, excluding duplicate time and identifiers."""
    required = {'source_table', 'source_column', 'display_name', 'unit_header_unverified', 'verification_status'}
    if not required.issubset(metadata.columns):
        raise ValueError(f'Missing variable metadata fields: {sorted(required - set(metadata))}')
    excluded = set(CANONICAL) | {'Time (h)', 'Batch ID', 'Fault flag', 'Batch reference(Batch_ref:Batch ref)'}
    result = metadata.loc[(metadata.source_table == 'observations') & ~metadata.source_column.isin(excluded)].copy()
    if result.source_column.duplicated().any():
        raise ValueError('Duplicate variable metadata')
    return result


def display_label(item: pd.Series) -> str:
    """Readable sidebar name, without unverified header metadata."""
    return str(item['display_name'])


def short_label(item: pd.Series) -> str:
    """Compact, unambiguous selection label; source name remains in metadata."""
    full = display_label(item)
    return {'Dissolved oxygen concentration': 'Dissolved oxygen'}.get(full, full)


def unit_label(item: pd.Series) -> str:
    """Never present header-derived units as verified."""
    kind = str(item.get('unit_kind', 'physical')).lower()
    if kind == 'dimensionless':
        return 'pH' if str(item.get('display_name')) == 'pH' else 'Dimensionless'
    if kind == 'categorical':
        return 'Category'
    if kind == 'identifier':
        return 'Identifier'
    unit = str(item.get('unit_display', '')).strip() or str(item.get('unit_header_unverified', '')).strip()
    status = str(item['verification_status']).strip().upper()
    return unit if status == 'VERIFIED' and unit else 'Unit unverified'



def ordered_batches(batches: pd.DataFrame) -> list[int]:
    ids = batches['canonical_batch_id'].astype(int).tolist()
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate batch identifier')
    return sorted(ids)


def neighbor(ids: list[int], current: int, move: int) -> int:
    if current not in ids:
        raise ValueError(f'Unknown batch: {current}')
    return ids[max(0, min(len(ids) - 1, ids.index(current) + move))]


def validate_selection(ids: list[int], selected: list[int], variables: list[str], valid_variables: list[str],
                       start: float, end: float) -> None:
    if not selected or len(selected) > MAX_OVERLAY_BATCHES or len(set(selected)) != len(selected):
        raise ValueError(f'Select 1–{MAX_OVERLAY_BATCHES} distinct batches')
    if set(selected) - set(ids):
        raise ValueError('Unknown batch selection')
    if not variables or len(set(variables)) != len(variables) or set(variables) - set(valid_variables):
        raise ValueError('Unknown, empty or duplicate variable selection')
    if not (0 <= start <= end):
        raise ValueError('Invalid time window')


def retrieve(directory: Path, selected: list[int], variables: list[str], start: float, end: float) -> pd.DataFrame:
    """Query only necessary source columns/rows; preserve all nulls and source row identifiers."""
    frames = [get_observations(directory, batch, variables, start, end) for batch in selected]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=[*CANONICAL, *variables])


def csv_bytes(frame: pd.DataFrame) -> bytes:
    """The CSV includes all selected original measurement columns and canonical source IDs."""
    return frame.to_csv(index=False, na_rep='', float_format='%.17g').encode('utf-8')


def make_chart(frame: pd.DataFrame, variable: str, selected: list[int], metadata: pd.DataFrame,
) -> go.Figure:
    """One variable per plot prevents incompatible unit scales and deceptive overlays."""
    record = metadata.loc[metadata.source_column == variable]
    if len(record) != 1:
        raise ValueError(f'Unknown/ambiguous variable: {variable}')
    fig = go.Figure()
    for index, batch in enumerate(selected):
        subset = frame.loc[frame.canonical_batch_id == batch].sort_values('source_row_id')
        valid_count = subset[variable].notna().sum()
        # Offline-style sparse series use markers; do not join missing intervals.
        sparse = valid_count <= max(12, len(subset) * 0.15)
        fig.add_trace(go.Scattergl(
            x=subset.batch_elapsed_hours, y=subset[variable],
            mode='markers' if sparse else 'lines+markers' if len(subset) < 40 else 'lines',
            connectgaps=False,
            name=f'Batch {batch}' + (' · Primary' if index == 0 else ''),
            marker={'size': 6 if sparse else 4, 'color': COLORS[index % len(COLORS)]},
            line={'color': COLORS[index % len(COLORS)], 'width': 3 if index == 0 else 1.8,
                  'dash': ('solid', 'dash', 'dot', 'dashdot', 'longdash', 'longdashdot')[index % 6]},
            customdata=subset[['canonical_batch_id', 'source_row_id']].to_numpy(),
            hovertemplate='Batch elapsed time: %{x:.2f} h<br>Value: %{y}<br>Source row: %{customdata[1]}<extra>%{fullData.name}</extra>',
        ))
    row = record.iloc[0]
    axis_unit = unit_label(row)
    fig.update_layout(
        title={'text': str(row['display_name']), 'x': 0.01},
        xaxis_title='Batch elapsed time (h)', yaxis_title=axis_unit,
        height=280, margin={'l': 12, 'r': 12, 't': 42, 'b': 12},
        legend={'orientation': 'h', 'y': 1.12, 'x': 1, 'xanchor': 'right'},
        hovermode='closest',
    )
    fig.layout.template = None  # Avoid inheriting Plotly's global theme; Streamlit styles embedded charts.
    return fig
