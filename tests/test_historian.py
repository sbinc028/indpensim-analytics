"""Pure V0.3 logic tests; no UI runtime or external data needed."""
import io
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from historian import (csv_bytes, display_label, short_label, unit_label, make_chart, neighbor, observation_variables,
                       ordered_batches, retrieve, validate_selection)
from query import get_variable_metadata

META = Path(__file__).resolve().parents[1] / 'data' / 'variable_metadata.csv'


def test_navigation_and_unknown_batch():
    ids = ordered_batches(pd.DataFrame({'canonical_batch_id': [3, 1, 2]}))
    assert ids == [1, 2, 3]
    assert neighbor(ids, 2, -1) == 1
    assert neighbor(ids, 1, -1) == 1
    assert neighbor(ids, 3, 1) == 3
    with pytest.raises(ValueError):
        neighbor(ids, 99, 1)
    with pytest.raises(ValueError):
        ordered_batches(pd.DataFrame({'canonical_batch_id': [1, 1]}))


def test_units_never_claim_verified():
    md = observation_variables(get_variable_metadata(META))
    assert len(md) > 5
    item = md.loc[md.source_column == 'pH(pH:pH)'].iloc[0]
    assert display_label(item) == 'pH'
    assert unit_label(item) == 'pH'
    assert 'Batch ID' not in md.source_column.tolist()
    assert 'source_row_id' not in md.source_column.tolist()


@pytest.mark.parametrize('selected,variables,start,end', [
    ([10], ['pH'], 3, 2), ([99], ['pH'], 0, 2), ([1], ['nope'], 0, 2),
    ([1, 1], ['pH'], 0, 2), ([1], [], 0, 2),
    (list(range(1, 8)), ['pH'], 0, 2),
])
def test_invalid_selections(selected, variables, start, end):
    with pytest.raises(ValueError):
        validate_selection(list(range(1, 8)), selected, variables, ['pH'], start, end)


def test_sparse_nulls_and_overlay_time_alignment():
    md = pd.DataFrame({'source_column': ['sparse'], 'display_name': ['Sparse'],
                       'unit_header_unverified': ['unknown'], 'verification_status': ['UNVERIFIED']})
    observations = pd.DataFrame({'source_row_id': [0, 1, 2, 3], 'canonical_batch_id': [1, 1, 2, 2],
                                 'batch_elapsed_hours': [0., 0.2, 0., 0.2],
                                 'sparse': [1., float('nan'), 4., 5.]})
    fig = make_chart(observations, 'sparse', [1, 2], md)
    assert len(fig.data) == 2
    assert list(fig.data[0].x) == [0., .2]
    assert list(fig.data[1].x) == [0., .2]
    assert pd.isna(fig.data[0].y[1])
    assert all(not trace.connectgaps for trace in fig.data)
    export = pd.read_csv(io.BytesIO(csv_bytes(observations)))
    pd.testing.assert_frame_equal(export, observations, check_dtype=False)
    assert list(export.source_row_id) == [0, 1, 2, 3]
    assert fig.layout.yaxis.title.text == 'Unit unverified'


def test_query_exact_window_and_export(tmp_path):
    pytest.importorskip('duckdb')
    pytest.importorskip('pyarrow')
    observations = pd.DataFrame({'source_row_id': [0, 1, 2, 3], 'canonical_batch_id': [1, 1, 2, 2],
                                 'batch_elapsed_hours': [0.0, .2, 0.0, .2],
                                 'sparse': [1., float('nan'), 3., 4.]})
    observations.to_parquet(tmp_path / 'observations.parquet', index=False)
    actual = retrieve(tmp_path, [1, 2], ['sparse'], 0.2, 0.2)
    assert list(actual.source_row_id) == [1, 3]
    assert pd.isna(actual.loc[0, 'sparse'])
    with pytest.raises(ValueError):
        retrieve(tmp_path, [1], ['invalid'], 0, 1)


def test_chart_defers_appearance_to_streamlit_and_preserves_measurements():
    md = pd.DataFrame({'source_column': ['pH'], 'display_name': ['pH'],
                       'unit_header_unverified': ['pH'], 'verification_status': ['UNVERIFIED']})
    frame = pd.DataFrame({'source_row_id': [10, 11], 'canonical_batch_id': [1, 1],
                          'batch_elapsed_hours': [0.0, 0.2], 'pH': [6.5, 6.6]})
    fig = make_chart(frame, 'pH', [1], md)
    assert fig.layout.paper_bgcolor is None
    assert fig.layout.plot_bgcolor is None
    assert fig.layout.font.color is None
    assert fig.layout.xaxis.gridcolor is None
    assert fig.layout.yaxis.gridcolor is None
    assert fig.layout.height == 280
    assert list(fig.data[0].y) == [6.5, 6.6]
    assert fig.layout.yaxis.title.text == 'Unit unverified'


def test_verified_unit_only_when_explicitly_verified():
    row = pd.Series({'display_name': 'Temperature', 'unit_header_unverified': 'K',
                     'verification_status': 'VERIFIED'})
    assert display_label(row) == 'Temperature'
    assert unit_label(row) == 'K'
    row['verification_status'] = 'UNVERIFIED'
    assert unit_label(row) == 'Unit unverified'


def test_compact_label_retains_full_metadata_name():
    row = pd.Series({'display_name': 'Dissolved oxygen concentration'})
    assert short_label(row) == 'Dissolved oxygen'
    assert display_label(row) == 'Dissolved oxygen concentration'
    assert short_label(pd.Series({'display_name': 'pH'})) == 'pH'


def test_chart_avoids_fixed_theme_palette():
    md = pd.DataFrame({'source_column': ['pH'], 'display_name': ['pH'],
                       'unit_header_unverified': ['unknown'], 'verification_status': ['UNVERIFIED']})
    frame = pd.DataFrame({'source_row_id': [1], 'canonical_batch_id': [1],
                          'batch_elapsed_hours': [0.0], 'pH': [7.0]})
    fig = make_chart(frame, 'pH', [1], md)
    assert fig.layout.template.to_plotly_json() == {}
    assert fig.layout.paper_bgcolor is None
    assert fig.layout.plot_bgcolor is None
    assert fig.layout.font.color is None
    assert fig.layout.height == 280
    assert fig.data[0].line.color == '#2563eb'


def test_streamlit_uses_native_plotly_theme():
    source = (Path(__file__).resolve().parents[1] / 'app.py').read_text(encoding='utf-8')
    assert 'theme=None' not in source
    assert 'st.context.theme' not in source
    assert 'st.plotly_chart(fig,' in source
    assert not (Path(__file__).resolve().parents[1] / '.streamlit' / 'config.toml').exists()
