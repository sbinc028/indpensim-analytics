"""Source-based, unweighted interval summaries for Historian inspections."""
from __future__ import annotations

import math
import numpy as np
import pandas as pd


def selection_bounds(event) -> tuple[float, float] | None:
    """Return exact horizontal box bounds only when supplied by the native event.

    Never derive interval edges from selected visible points: vertical clipping
    would silently shorten the resulting interval.
    """
    selection = (event or {}).get('selection', {})
    boxes = selection.get('box', []) or selection.get('boxes', []) or []
    if len(boxes) != 1:
        return None
    box = boxes[0]
    xs = box.get('x') if isinstance(box, dict) else None
    if not isinstance(xs, (tuple, list)) or len(xs) != 2:
        return None
    try:
        a, b = map(float, xs)
    except (TypeError, ValueError):
        return None
    return (min(a, b), max(a, b)) if math.isfinite(a) and math.isfinite(b) else None


def interval_summary(observations: pd.DataFrame, signal: str, start: float, end: float) -> dict:
    """Inclusive time slice of raw source rows; first/last use source time then row ID."""
    if not math.isfinite(float(start)) or not math.isfinite(float(end)) or start > end:
        raise ValueError('Invalid elapsed-time interval')
    required = {'batch_elapsed_hours', 'source_row_id', signal}
    if not required.issubset(observations):
        raise ValueError('Missing source observation fields')
    time = pd.to_numeric(observations.batch_elapsed_hours, errors='coerce')
    mask = np.isfinite(time) & time.between(start, end, inclusive='both')
    subset = observations.loc[mask].copy()
    subset['_time'] = time.loc[mask]
    vals = pd.to_numeric(subset[signal], errors='coerce').replace([np.inf, -np.inf], np.nan)
    eligible = len(subset)
    finite = subset.loc[vals.notna()].copy()
    finite['_value'] = vals.loc[vals.notna()]
    finite = finite.sort_values(['_time', 'source_row_id'], kind='stable')
    data = finite['_value']
    n = len(data)
    return dict(start=float(start), end=float(end), duration=float(end-start),
        first_time=float(finite.iloc[0]['_time']) if n else None,
        last_time=float(finite.iloc[-1]['_time']) if n else None,
        first=float(data.iloc[0]) if n else None,
        last=float(data.iloc[-1]) if n else None,
        minimum=float(data.min()) if n else None,
        maximum=float(data.max()) if n else None,
        mean=float(data.mean()) if n else None,
        sample_sd=float(data.std(ddof=1)) if n >= 2 else None,
        range=float(data.max()-data.min()) if n else None,
        valid_count=n, eligible_count=eligible,
        coverage_pct=100*n/eligible if eligible else None)
