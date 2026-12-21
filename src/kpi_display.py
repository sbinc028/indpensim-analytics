"""V0.4.1 presentation-only helpers; never modify numerical KPI data or exports."""
from __future__ import annotations

import math
from decimal import Decimal

import pandas as pd

from src.analytics import METRICS
from src.historian import unit_label

# Display precision only; the source data and exported CSV are not rounded.
DECIMALS = {
    'duration_hours': 1, 'observation_count': 0, 'peak_penicillin': 2,
    'final_penicillin': 2, 'final_volume': 0, 'mean_ph': 2,
    'mean_temperature': 2, 'peak_biomass': 2, 'yield_total': 0,
    'harvest_during': 0, 'harvest_end': 0,
}


def format_number(value, key: str, signed: bool = False) -> str:
    """Human-readable decimal output, N/A for missing/non-finite values."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 'N/A'
    if not math.isfinite(number):
        return 'N/A'
    precision = DECIMALS[key]
    if round(number, precision) == 0:
        number = 0.0  # Avoid negative zero.
    return f'{number:{"+" if signed else ""},.{precision}f}'


def kpi_unit(key: str, metadata: pd.DataFrame) -> str:
    if key == 'duration_hours':
        return 'h'
    if key == 'observation_count':
        return 'count'
    source = METRICS[key][1]
    match = metadata.loc[metadata.source_column == source]
    return unit_label(match.iloc[0]) if len(match) == 1 else 'Unit unverified'


def kpi_label(key: str, metadata: pd.DataFrame) -> str:
    name = METRICS[key][0]
    unit = kpi_unit(key, metadata)
    return name if unit == 'pH' and key == 'mean_ph' else f'{name} ({unit})'


def formatted_table(kpis: pd.DataFrame, metadata: pd.DataFrame,
                    primary: int, additional: list[int], sort_key: str,
                    ascending: bool) -> pd.DataFrame:
    """Sorted, human-readable display copy. Never use this for CSV export."""
    ordered = kpis.sort_values(sort_key, ascending=ascending, kind='stable', na_position='last')
    shown = pd.DataFrame(index=ordered.index)
    def batch_label(bid):
        bid = int(bid)
        return f'▶ {bid:03d} · Primary' if bid == primary else (
            f'● {bid:03d} · Overlay' if bid in additional else f'{bid:03d}')
    shown['Batch'] = ordered.canonical_batch_id.map(batch_label)
    for key in METRICS:
        shown[kpi_label(key, metadata)] = ordered[key].map(lambda v: format_number(v, key))
    return shown


def highlight_rows(row: pd.Series) -> list[str]:
    """Transparent tints blend with the viewer's native light/dark theme."""
    label = row.iloc[0]
    if '· Primary' in label:
        style = 'background-color: rgba(37, 99, 235, 0.22); font-weight: bold'
    elif '· Overlay' in label:
        style = 'background-color: rgba(16, 185, 129, 0.16)'
    else:
        style = ''
    return [style] * len(row)


def hover_text(batch_id: int, value, key: str, unit: str, median) -> str:
    """Full numeric precision in hover; no scientific notation."""
    def precise(number):
        if number is None or pd.isna(number) or not math.isfinite(float(number)):
            return 'N/A'
        return format(Decimal(str(float(number))), ',f')
    displayed_unit = '' if unit == 'pH' else f' {unit}'
    difference = (float(value) - float(median)) if pd.notna(value) and median is not None else None
    return (f'Batch {int(batch_id):03d}<br>Value: {precise(value)}{displayed_unit}'
            f'<br>Fleet median: {precise(median)}{displayed_unit}'
            f'<br>Difference: {"+" if difference is not None and difference > 0 else ""}{precise(difference)}{displayed_unit}')
