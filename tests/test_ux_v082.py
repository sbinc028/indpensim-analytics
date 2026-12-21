"""V0.8.2: exact observation picker and display-only precision guards."""
import math
import pandas as pd
from src.interaction import (adaptive_display_number, exact_observation_choices,
                             force_inspect, inspect, valid_inspection)


def test_adaptive_display_distinguishes_small_nonzero_from_zero():
    assert adaptive_display_number(0, 2) == '0.00'
    assert adaptive_display_number(0.0001234, 2) != '0.00'
    assert adaptive_display_number(-0.0001234, 2) != '-0.00'
    assert adaptive_display_number(6.5, 2) == '6.50'
    assert adaptive_display_number(float('nan'), 2) == 'N/A'


def test_observation_picker_excludes_nonfinite_and_other_batches():
    f = pd.DataFrame({'canonical_batch_id': [1, 1, 1, 2, 1],
                      'source_row_id': [11, 12, 13, 14, 15],
                      'pH': [6.5, math.nan, math.inf, 6.4, 6.3]})
    assert exact_observation_choices(f, 1, 'pH') == [11, 15]
    assert exact_observation_choices(f, 2, 'pH') == [14]
    assert exact_observation_choices(f, 1, 'missing') == []


def test_signal_summary_inspector_state_and_pinning():
    summary = force_inspect('signal_summary', batch_id=1, signal='pH')
    assert valid_inspection(summary, [1, 2], signal_names=['pH'])
    assert not valid_inspection(summary, [1, 2], signal_names=['temp'])
    summary['pinned'] = True
    assert inspect(summary, 'batch', batch_id=2) == summary
    assert force_inspect('batch', batch_id=2)['payload']['batch_id'] == 2
