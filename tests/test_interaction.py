"""V0.5.1 deterministic UI data-mapping/state tests, independent of Streamlit."""
import pandas as pd
import pytest

from src.batch_statistics import histogram_counts, summary_csv, statistical_summary
from src.interaction import (DEFAULT_SETTINGS, batch_inspector, defaults, display_number,
    force_inspect, histogram_members, inspect, normalize_settings, selected_scatter_batch,
    selected_signal_record, valid_inspection)
from src.kpi_scatter import scatter_chart
from src.historian import make_chart


def sample():
    return pd.DataFrame({'canonical_batch_id': [3, 1, 2, 4],
                         'peak_penicillin': [30., 20., float('nan'), 50.]})


def meta():
    return pd.DataFrame([dict(source_column='Penicillin concentration(P:g/L)',
            verification_status='VERIFIED', unit_kind='physical', unit_display='g/L',
            unit_header_unverified='g/L')])


def test_settings_defaults_independent_reset_and_invalid_types():
    a, b = defaults(), defaults()
    a['precision'] = 4
    assert b == DEFAULT_SETTINGS
    assert normalize_settings({'precision': 19, 'chart_density': 'broken', 'gridlines': 0}) == b
    assert normalize_settings({'precision': 3, 'gridlines': False})['precision'] == 3


def test_pin_and_explicit_override_and_stale():
    item = inspect(None, 'batch', batch_id=3)
    item['pinned'] = True
    assert inspect(item, 'kpi', batch_id=1, kpi='peak_penicillin') == item
    replacement = force_inspect('kpi', batch_id=1, kpi='peak_penicillin')
    assert replacement['pinned'] is False
    assert valid_inspection(replacement, [1, 3])
    assert not valid_inspection(replacement, [3])
    assert not valid_inspection(force_inspect('signal', batch_id=3, signal='x', row_id=1), [3], signal_names=['y'])
    assert not valid_inspection(force_inspect('distribution', kpi='peak_penicillin', bin_index='2'), [3])


def test_scatter_point_identity_not_chart_order():
    kpis = sample()
    fig = scatter_chart(kpis, 'peak_penicillin', 1, [3], 'g/L', {'marker_size': 'large'})
    # Primary is 1, overlay 3, neutral 4, in different trace order than input.
    assert set(int(row[0]) for t in fig.data for row in t.customdata) == {1, 2, 3, 4}
    for curve, trace in enumerate(fig.data):
        for point_idx, cd in enumerate(trace.customdata):
            event = {'selection': {'points': [{'curve_number': curve, 'point_index': point_idx}]}}
            assert selected_scatter_batch(event, fig) == cd[0]
    assert selected_scatter_batch({'selection': {'points': [{'curve_number': 99, 'point_index': 0}]}}, fig) is None
    assert fig.layout.yaxis.range[0] > 0
    assert len(fig.layout.shapes) == 1
    assert len(scatter_chart(kpis, 'peak_penicillin', 1, [], 'g/L', {'fleet_median': False}).layout.shapes) == 0


def test_historian_source_row_mapping():
    frame = pd.DataFrame({'canonical_batch_id': [3, 3], 'source_row_id': [30, 31],
                          'batch_elapsed_hours': [0., 1.], 'demo': [2., 4.]})
    metadata = pd.DataFrame([dict(source_column='demo', display_name='Demo',
                verification_status='UNVERIFIED', unit_kind='physical', unit_display='?',
                unit_header_unverified='?', source_table='observations')])
    fig = make_chart(frame, 'demo', [3], metadata)
    event = {'selection': {'points': [{'curve_number': 0, 'point_index': 1}]}}
    assert selected_signal_record(event, fig) == (3, 31)


def test_histogram_members_all_bins_and_export_precision():
    kpis = sample()
    counts, edges = histogram_counts(kpis, 'peak_penicillin')
    members = []
    for idx, expected in enumerate(counts):
        low, high, frame = histogram_members(kpis, 'peak_penicillin', idx)
        assert low == edges[idx] and high == edges[idx + 1]
        assert len(frame) == expected
        members.extend(frame.canonical_batch_id.to_list())
    assert sorted(members) == [1, 3, 4]
    with pytest.raises(ValueError):
        histogram_members(kpis, 'peak_penicillin', len(counts))
    stats = statistical_summary(kpis, 'peak_penicillin', meta())
    assert b'VERIFIED' in summary_csv(stats)
    assert stats.iloc[0]['n'] == 3
    assert display_number(stats.iloc[0]['mean'], 2) != display_number(stats.iloc[0]['mean'], 4)
    assert str(stats.iloc[0]['mean']).encode() in summary_csv(stats)


def test_batch_inspector_value_and_missing_coverage():
    kpis = pd.DataFrame({'canonical_batch_id': [1, 2], 'peak_penicillin': [20., None]})
    from src.analytics import METRICS
    # batch_inspector covers every existing KPI, using original metric definitions.
    for key in METRICS:
        if key not in kpis:
            kpis[key] = [10., 20.]
    coverage = pd.DataFrame([dict(canonical_batch_id=1, kpi=key, valid_count=1) for key in METRICS])
    rows = batch_inspector(kpis, coverage, 1, meta())
    peak = next(r for r in rows if r['key'] == 'peak_penicillin')
    assert peak['value'] == peak['median'] == 20
    assert peak['valid_count'] == 1
    assert peak['unit'] == 'g/L'
    with pytest.raises(ValueError):
        batch_inspector(kpis, coverage, 999, meta())
