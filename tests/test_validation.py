"""Focused deterministic checks for source audit behavior."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from validate_data import audit, reconstruct_batches


def test_reconstruction_on_resets():
    t = pd.Series([.2, .4, .6, .2, .4, .2])
    assert reconstruct_batches(t).tolist() == [1, 1, 1, 2, 2, 3]


def test_reconstruction_rejects_missing_time():
    with pytest.raises(ValueError):
        reconstruct_batches(pd.Series([.2, float('nan')]))


def test_duplicate_and_missing_required_columns_report_fail():
    result = audit(pd.DataFrame({'Time (h)': [.2]}), pd.DataFrame({'Batch ref': [1]}))
    assert any(f['check']=='required_columns' and f['status']=='FAIL' for f in result['findings'])


def test_time_grouping_has_no_source_mutation():
    t = pd.Series([.2, .4, .2, .4], name='Time (h)')
    old = t.copy()
    reconstruct_batches(t)
    pd.testing.assert_series_equal(t, old)


def test_no_silent_fixes_when_inconsistent_statistics():
    batches = pd.DataFrame({
        'Time (h)': [.2,.4,.2,.4],
        'Fault reference(Fault_ref:Fault ref)': [0,0,1,0],
        'Batch ID': [120, 121, 130, 131], 'Fault flag': [200, 201, 202, 203],
        'Offline Penicillin concentration(P_offline:P(g L^{-1}))': [None, 1, None, 2]})
    stats = pd.DataFrame({'Batch ref': [1,2], 'Fault ref(0-NoFault 1-Fault)': [0,1],
                          'a': [1,1], 'b': [2,2], 'total': [5,3]})
    before = batches.copy(deep=True)
    findings = audit(batches, stats)['findings']
    assert any(f['check']=='harvest_arithmetic' and f['status']=='WARNING' for f in findings)
    pd.testing.assert_frame_equal(batches, before)
