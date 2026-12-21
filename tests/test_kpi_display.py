"""V0.4.1 UI formatting regression tests (no Streamlit dependency)."""
from pathlib import Path

import numpy as np
import pandas as pd

from src.kpi_display import (format_number, kpi_unit, kpi_label, formatted_table,
                             highlight_rows, hover_text)
from src.query import get_variable_metadata

META = get_variable_metadata(Path(__file__).resolve().parents[1] / 'data/variable_metadata.csv')


def test_display_numbers_never_use_scientific_notation():
    assert format_number(78879.235, 'final_volume') == '78,879'
    assert format_number(2786400, 'yield_total') == '2,786,400'
    assert format_number(-370200, 'harvest_end') == '-370,200'
    assert format_number(29.409, 'peak_penicillin') == '29.41'
    assert format_number(-0.001, 'mean_ph') == '0.00'
    assert format_number(np.nan, 'mean_ph') == 'N/A'
    assert format_number(np.inf, 'mean_ph') == 'N/A'
    assert format_number(None, 'mean_ph') == 'N/A'


def test_unit_labels_metadata_and_unverified_yield():
    assert kpi_unit('duration_hours', META) == 'h'
    assert kpi_unit('observation_count', META) == 'count'
    assert kpi_unit('mean_ph', META) == 'pH'
    assert kpi_label('mean_ph', META) == 'Mean pH'
    assert kpi_unit('peak_penicillin', META) == 'g/L'
    assert kpi_unit('yield_total', META) == 'Unit unverified'
    assert 'Unit unverified' in kpi_label('harvest_end', META)


def test_highlighting_tracks_id_after_sort_and_preserves_source_data():
    from src.analytics import METRICS
    frame = pd.DataFrame({'canonical_batch_id': [1, 2, 3],
                          **{key: [10000.1, np.nan, 3.0] for key in METRICS}})
    unchanged = frame.copy(deep=True)
    table = formatted_table(frame, META, 1, [3], 'peak_penicillin', True)
    assert table.iloc[0, 0].startswith('● 003')
    assert table.iloc[1, 0].startswith('▶ 001')
    assert table.iloc[2, 0] == '002'
    assert 'background-color' in highlight_rows(table.iloc[0])[0]
    assert 'background-color' in highlight_rows(table.iloc[1])[0]
    assert highlight_rows(table.iloc[2]) == [''] * len(table.columns)
    assert '10,000.10' in table.iloc[1].tolist()
    assert 'N/A' in table.iloc[2].tolist()
    pd.testing.assert_frame_equal(frame, unchanged)


def test_hover_has_full_value_units_and_delta():
    text = hover_text(1, 2786400.125, 'yield_total', 'Unit unverified', 2000000)
    assert '2,786,400.125' in text and '786,400.125' in text
    assert 'Unit unverified' in text and 'e+' not in text
    assert 'N/A' in hover_text(2, np.nan, 'mean_ph', 'pH', None)
