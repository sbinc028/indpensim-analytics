"""V0.5 regression against independent Pandas computations."""
from pathlib import Path
import io
import numpy as np
import pandas as pd
import pytest
from src.analytics import METRICS
from src.query import get_variable_metadata
from src.batch_statistics import (valid_observations, statistical_summary, histogram_counts,
                                  histogram_chart, box_chart, summary_csv)
from src.kpi_scatter import scatter_chart
from src.kpi_display import kpi_unit

META = get_variable_metadata(Path(__file__).resolve().parents[1] / 'data/variable_metadata.csv')
KEY = 'peak_penicillin'


def frame(vals, key=KEY):
    return pd.DataFrame({'canonical_batch_id': list(range(1, len(vals)+1)), key: vals})


def test_reference_statistics():
    vals = pd.Series([1., 2., 3., 4., 9.])
    s = statistical_summary(frame(vals), KEY, META).iloc[0]
    assert s['n'] == 5
    for field, reference in [('mean', vals.mean()), ('median', vals.median()),
                             ('sd', vals.std(ddof=1)), ('p5', vals.quantile(.05, interpolation='linear')),
                             ('p25', vals.quantile(.25, interpolation='linear')),
                             ('p75', vals.quantile(.75, interpolation='linear')),
                             ('p95', vals.quantile(.95, interpolation='linear')),
                             ('iqr', vals.quantile(.75)-vals.quantile(.25)),
                             ('cv_pct', 100*vals.std(ddof=1)/abs(vals.mean()))]:
        assert s[field] == pytest.approx(reference)


def test_exclusion_and_histogram_accounting():
    data = frame([1., None, np.inf, 2., -np.inf, 3.])
    s = statistical_summary(data, KEY, META).iloc[0]
    assert s['n'] == 3
    assert valid_observations(data, KEY).canonical_batch_id.tolist() == [1,4,6]
    counts, edges = histogram_counts(data, KEY)
    assert sum(counts) == 3 and len(edges) == len(counts)+1
    assert sum(histogram_chart(data, KEY, 'g/L').data[0].y) == 3


def test_single_all_null_zero_mean():
    one = statistical_summary(frame([5.]), KEY, META).iloc[0]
    assert one['n'] == 1 and one['mean'] == 5 and pd.isna(one['sd']) and pd.isna(one['cv_pct'])
    empty = statistical_summary(frame([None, np.nan]), KEY, META).iloc[0]
    assert empty['n'] == 0
    assert all(pd.isna(empty[k]) for k in ('mean','median','sd','p5','p25','p75','p95','iqr','cv_pct'))
    assert histogram_counts(frame([None]), KEY)[0].size == 0
    assert len(box_chart(frame([None]), KEY, 'g/L').data) == 0
    zero = statistical_summary(frame([-2.,2.]), KEY, META).iloc[0]
    assert zero['n'] == 2 and zero['mean'] == 0 and pd.isna(zero['cv_pct'])


def test_scatter_mapping_median_and_highlights():
    data = pd.DataFrame({'canonical_batch_id':[30,10,20,40], KEY:[7.,8.,9.,None]})
    fig = scatter_chart(data, KEY, 10, [20], 'g/L')
    by_name = {t.name:t for t in fig.data}
    assert list(by_name['Primary batch'].x) == [10]
    assert list(by_name['Primary batch'].y) == [8.]
    assert list(by_name['Additional selection'].x) == [20]
    assert list(by_name['Additional selection'].y) == [9.]
    assert list(by_name['Other batches'].x) == [30,40]
    assert by_name['Primary batch'].marker.color == '#2563eb'
    assert by_name['Additional selection'].marker.color == '#64748b'  # V0.8.1 neutral overlay palette
    assert any(s.line.dash == 'dash' for s in fig.layout.shapes)
    assert any('Fleet median' in str(a.text) for a in fig.layout.annotations)
    assert fig.layout.yaxis.range[0] > 0
    assert 'Batch 010' in by_name['Primary batch'].text[0]


def test_unit_metadata_and_export_round_trip():
    s = statistical_summary(frame([1.123456789012345, 2.]), KEY, META)
    assert s.iloc[0]['unit'] == kpi_unit(KEY, META) == 'g/L'
    assert s.iloc[0]['unit_validation_status'] == 'VERIFIED'
    y = statistical_summary(frame([1.123456789012345, 2.], 'yield_total'), 'yield_total', META)
    assert y.iloc[0]['unit'] == 'Unit unverified' and y.iloc[0]['unit_validation_status'] == 'UNVERIFIED'
    out = pd.read_csv(io.BytesIO(summary_csv(s)))
    assert out.loc[0,'n'] == 2
    assert out.loc[0,'mean'] == pytest.approx(s.iloc[0]['mean'], abs=1e-14)
    assert out.loc[0,'unit_validation_status'] == 'VERIFIED'
    assert out.loc[0,'unit'] == 'g/L'
    assert len(summary_csv(s).decode().splitlines()[1].split(',')[5]) >= 16


def test_invalid_batch_identity_rejected():
    with pytest.raises(ValueError):
        valid_observations(pd.DataFrame({'canonical_batch_id':[1,1], KEY:[2,3]}), KEY)
