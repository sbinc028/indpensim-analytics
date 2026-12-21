"""Pure V0.5.1 inspector/settings state and selection mapping; no Streamlit dependency."""
from __future__ import annotations

from copy import deepcopy
import math

import pandas as pd

from src.analytics import METRICS, fleet_comparison
from src.batch_statistics import histogram_counts, statistical_summary, valid_observations, unit_status
from src.kpi_display import kpi_unit

DEFAULT_SETTINGS = {
    'inspector_position': 'right', 'chart_density': 'compact',
    'auto_open': True, 'marker_size': 'medium', 'fleet_median': True,
    'gridlines': True, 'detailed_hover': True, 'precision': 2,
    'unit_details': True, 'retain_context': True,
}
CHOICES = {'inspector_position': ('left', 'top', 'right'),
           'chart_density': ('compact', 'comfortable'),
           'marker_size': ('small', 'medium', 'large'), 'precision': (2, 3, 4)}


def defaults() -> dict:
    return deepcopy(DEFAULT_SETTINGS)


def normalize_settings(settings: dict | None) -> dict:
    result = defaults()
    for key, value in (settings or {}).items():
        if key not in result:
            continue
        if key in CHOICES and value not in CHOICES[key]:
            continue
        if key not in CHOICES and type(value) is not bool:
            continue
        result[key] = value
    return result


def inspect(current: dict | None, kind: str, **payload) -> dict:
    """Unsolicited point selection cannot overwrite a pinned inspector."""
    if current and current.get('pinned'):
        return current
    if kind not in ('batch', 'kpi', 'signal', 'signal_summary', 'distribution', 'interval'):
        raise ValueError('Unsupported inspector kind')
    return {'kind': kind, 'payload': payload, 'pinned': False}


def force_inspect(kind: str, **payload) -> dict:
    """Explicit inspector action may replace a pinned inspection."""
    return inspect(None, kind, **payload)


def valid_inspection(item: dict | None, ids, kpi_keys=METRICS.keys(), signal_names=()) -> bool:
    if not isinstance(item, dict) or item.get('kind') not in ('batch', 'kpi', 'signal', 'signal_summary', 'distribution', 'interval'):
        return False
    data = item.get('payload', {})
    kind = item['kind']
    if kind in ('batch', 'kpi', 'signal', 'signal_summary', 'interval') and data.get('batch_id') not in ids:
        return False
    if kind in ('kpi', 'distribution') and data.get('kpi') not in kpi_keys:
        return False
    if kind in ('signal', 'signal_summary', 'interval') and data.get('signal') not in signal_names:
        return False
    if kind == 'interval' and (not isinstance(data.get('start'), (int, float)) or not isinstance(data.get('end'), (int, float))):
        return False
    if kind == 'distribution' and not isinstance(data.get('bin_index'), int):
        return False
    return True


def selected_scatter_batch(event: dict, fig) -> int | None:
    """Use attached identity, never point index or visual order alone."""
    points = (event or {}).get('selection', {}).get('points', [])
    for point in points:
        curve, index = point.get('curve_number'), point.get('point_index')
        if not isinstance(curve, int) or not isinstance(index, int):
            continue
        if curve < 0 or curve >= len(fig.data) or index < 0:
            continue
        trace = fig.data[curve]
        data = getattr(trace, 'customdata', None)
        if data is None or index >= len(data):
            continue
        try:
            return int(data[index][0])
        except (IndexError, TypeError, ValueError):
            continue
    return None


def selected_signal_record(event: dict, fig) -> tuple[int, int] | None:
    points = (event or {}).get('selection', {}).get('points', [])
    for point in points:
        curve, index = point.get('curve_number'), point.get('point_index')
        if not isinstance(curve, int) or not isinstance(index, int):
            continue
        if curve < 0 or curve >= len(fig.data):
            continue
        data = getattr(fig.data[curve], 'customdata', None)
        if data is None or not 0 <= index < len(data):
            continue
        try:
            batch_id, row_id = map(int, data[index][:2])
            return batch_id, row_id
        except (TypeError, ValueError, IndexError):
            continue
    return None


def histogram_members(kpis: pd.DataFrame, key: str, index: int):
    counts, edges = histogram_counts(kpis, key)
    if not 0 <= index < len(counts):
        raise ValueError('Invalid histogram bin')
    valid = valid_observations(kpis, key)
    lower, upper = float(edges[index]), float(edges[index + 1])
    # NumPy histograms include the right edge in the final bin only.
    mask = (valid[key] >= lower) & ((valid[key] <= upper) if index == len(counts) - 1 else (valid[key] < upper))
    members = valid.loc[mask].copy()
    if len(members) != int(counts[index]):
        raise ValueError('Histogram accounting mismatch')
    return lower, upper, members


def batch_inspector(kpis: pd.DataFrame, coverage: pd.DataFrame, batch_id: int, metadata: pd.DataFrame):
    row = kpis.loc[kpis.canonical_batch_id == batch_id]
    if len(row) != 1:
        raise ValueError('Unknown/ambiguous batch')
    values = []
    for key, (name, _, _) in METRICS.items():
        comparison = fleet_comparison(kpis, batch_id, key)
        detail = coverage.loc[(coverage.canonical_batch_id == batch_id) & (coverage.kpi == key)]
        values.append({'key': key, 'name': name, 'unit': kpi_unit(key, metadata),
                       'value': comparison['selected'], 'median': comparison['median'],
                       'percent_delta': comparison['percent_delta'],
                       'valid_count': int(detail.iloc[0]['valid_count']) if len(detail) == 1 else None})
    return values


def display_number(value, precision: int) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 'N/A'
    if not math.isfinite(number):
        return 'N/A'
    return f'{0 if round(number, precision) == 0 else number:,.{precision}f}'


def adaptive_display_number(value, precision: int = 2) -> str:
    """Display small finite nonzero values without falsely implying exact zero."""
    number = float(value) if value is not None else math.nan
    if not math.isfinite(number):
        return 'N/A'
    if number == 0 or abs(number) >= 0.5 * 10 ** (-precision):
        return f'{number:,.{precision}f}'
    return f'{number:.3g}'


def exact_observation_choices(frame: pd.DataFrame, batch_id: int, signal: str) -> list[int]:
    """Return only finite real source rows; no interpolation or generated coordinates."""
    if signal not in frame or not {'canonical_batch_id', 'source_row_id'} <= set(frame.columns):
        return []
    subset = frame.loc[frame.canonical_batch_id == batch_id, ['source_row_id', signal]].copy()
    values = pd.to_numeric(subset[signal], errors='coerce')
    return subset.loc[values.map(math.isfinite), 'source_row_id'].astype(int).tolist()
