"""V0.6 pairwise completeness, associations, provenance and point identity."""
from io import BytesIO
import math

import numpy as np
import pandas as pd
import pytest

from src.kpi_relationships import paired_observations, correlation_statistics, paired_export, relationship_chart
from src.interaction import defaults, normalize_settings, selected_scatter_batch

X = 'peak_penicillin'
Y = 'yield_total'


def sample():
    return pd.DataFrame({'canonical_batch_id': [91, 2, 44, 7, 15, 20],
                         X: [1.123456789012345, 2., 3., 4., np.inf, None],
                         Y: [2., 4., 6., np.nan, 7., -np.inf]})


def metadata():
    return pd.DataFrame([{'source_column': 'Penicillin concentration(P:g/L)',
                          'verification_status': 'VERIFIED', 'unit_kind': 'physical',
                          'unit_display': 'g/L', 'unit_header_unverified': 'g/L'},
                         {'source_column': 'Penicllin_yield_total (kg)',
                          'verification_status': 'UNVERIFIED', 'unit_kind': 'physical',
                          'unit_display': 'kg', 'unit_header_unverified': 'kg'}])


def test_pairs_filter_nonfinite_and_preserve_identity():
    pairs = paired_observations(sample(), X, Y)
    assert pairs.canonical_batch_id.tolist() == [91, 2, 44]
    assert pairs.iloc[0][X] == sample().iloc[0][X]
    assert pairs.columns.tolist() == ['canonical_batch_id', X, Y]
    with pytest.raises(ValueError):
        paired_observations(sample(), 'not_a_kpi', Y)
    with pytest.raises(ValueError):
        paired_observations(pd.concat([sample(), sample().iloc[[0]]]), X, Y)


def test_correlations_and_rank_ties():
    pairs = pd.DataFrame({X: [10, 20, 20, 40], Y: [2, 4, 6, 8]})
    stats = correlation_statistics(pairs, X, Y)
    assert stats['n'] == 4
    assert stats['pearson'] == pytest.approx(pairs[X].corr(pairs[Y]))
    assert stats['spearman'] == pytest.approx(pairs[X].corr(pairs[Y], method='spearman'))
    perfect = paired_observations(sample(), X, Y)
    assert correlation_statistics(perfect, X, Y)['spearman'] == pytest.approx(1)


def test_undefined_and_identical_axes():
    for xs, ys in [([1], [2]), ([1, 1, 1], [1, 2, 3]), ([1, 2, 3], [4, 4, 4])]:
        frame = pd.DataFrame({X: xs, Y: ys})
        assert correlation_statistics(frame, X, Y) == {'n': len(frame), 'pearson': None, 'spearman': None}
    pair = paired_observations(sample(), X, X)
    assert pair.canonical_batch_id.tolist() == [91, 2, 44, 7]
    stats = correlation_statistics(pair, X, X)
    assert stats['n'] == 4 and stats['pearson'] == pytest.approx(1) and stats['spearman'] == pytest.approx(1)


def test_export_precision_identifiers_and_unit_evidence():
    pairs = paired_observations(sample(), X, Y)
    payload = paired_export(pairs, X, Y, metadata())
    parsed = pd.read_csv(BytesIO(payload))
    assert parsed.canonical_batch_id.tolist() == [91, 2, 44]
    assert parsed.iloc[0][X] == pytest.approx(pairs.iloc[0][X], abs=1e-15)
    assert b'1.123456789012345' in payload
    assert set(parsed[f'{X}_unit_validation']) == {'VERIFIED'}
    assert set(parsed[f'{Y}_unit_validation']) == {'UNVERIFIED'}
    assert set(parsed[f'{Y}_source_table']) == {'batches'}
    self_payload = paired_export(paired_observations(sample(), X, X), X, X, metadata())
    assert self_payload.decode().splitlines()[0].count(X) == 5  # one value plus four evidence fields


def test_chart_trace_ids_symbols_and_selection():
    pairs = paired_observations(sample(), X, Y)
    fig = relationship_chart(pairs, X, Y, metadata(), primary=2, inspected=91, additional=[44])
    traces = {trace.name: trace for trace in fig.data}
    assert traces['Primary'].marker.symbol == 'star'
    assert traces['Inspected'].marker.symbol == 'x'
    assert traces['Overlay'].marker.symbol == 'diamond'
    assert set(int(v[0]) for t in fig.data for v in t.customdata) == {91, 2, 44}
    for curve, trace in enumerate(fig.data):
        for i, value in enumerate(trace.customdata):
            assert selected_scatter_batch({'selection': {'points': [
                {'curve_number': curve, 'point_index': i}]}}, fig) == value[0]


def test_settings_positions_migration_and_pin():
    assert defaults()['inspector_position'] == 'right'
    for position in ['left', 'top', 'right']:
        assert normalize_settings({'inspector_position': position})['inspector_position'] == position
    for obsolete in ['below', 'hidden']:
        assert normalize_settings({'inspector_position': obsolete})['inspector_position'] == 'right'


def test_existing_fleet_scatter_highlights_inspected_without_duplicate_ids():
    from src.kpi_scatter import scatter_chart
    frame = sample()[['canonical_batch_id', X]]
    fig = scatter_chart(frame, X, primary=2, additional=[44, 91], unit='g/L', inspected=91)
    markers = {t.name: t.marker.symbol for t in fig.data}
    assert markers['Primary batch'] == 'star'
    assert markers['Additional selection'] == 'diamond'
    assert markers['Inspected batch'] == 'x'
    result_ids = [int(c[0]) for t in fig.data for c in t.customdata]
    assert len(result_ids) == len(set(result_ids))
