"""V0.9 independent numerical and data-integrity regression tests."""
import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import linkage
from scipy.spatial.distance import pdist

from src.multivariate import (prepare_matrix, signal_features, pca, nearest,
                              feature_differences, hierarchy, clusters, correlations)


def fixture():
    data = pd.DataFrame({'canonical_batch_id': [3, 1, 4, 2],
                         'a': [3., 1., 4., 2.], 'b': [9., 3., 12., 6.],
                         'source_outcome': [8., 4., 7., 6.], 'flat': [5., 5., 5., 5.]})
    descriptions = pd.DataFrame({'feature': ['a', 'b', 'source_outcome', 'flat'],
                                 'feature_type': ['Calculated KPI', 'Calculated KPI', 'Source-reported outcome', 'Calculated KPI'],
                                 'unit_status': ['VERIFIED'] * 4})
    return data, descriptions


def test_feature_matrix_deterministic_population_sd():
    df, desc = fixture()
    a = prepare_matrix(df, ['a', 'b'], desc)
    b = prepare_matrix(df.iloc[::-1], ['a', 'b'], desc)
    pd.testing.assert_frame_equal(a.standardized, b.standardized)
    assert a.raw.index.tolist() == [1, 2, 3, 4]
    assert np.allclose(a.standardized.mean(), 0)
    assert np.allclose(a.standardized.std(ddof=0), 1)
    assert a.parameters.eligible_n.tolist() == [4, 4]
    assert a.metadata.source_column.tolist() if 'source_column' in a.metadata else True


def test_missing_nonfinite_complete_case_and_batch_ids():
    df, desc = fixture()
    df.loc[df.canonical_batch_id == 2, 'a'] = np.inf
    df.loc[df.canonical_batch_id == 4, 'b'] = np.nan
    result = prepare_matrix(df, ['a', 'b'], desc)
    assert result.standardized.index.tolist() == [1, 3]
    assert result.excluded_batches.canonical_batch_id.tolist() == [2, 4]
    assert result.coverage.loc[2, 'a'] == False
    assert result.coverage.loc[4, 'b'] == False
    assert df.loc[df.canonical_batch_id == 2, 'a'].iloc[0] == np.inf


def test_constant_feature_excluded_without_losing_cohort():
    df, desc = fixture()
    matrix = prepare_matrix(df, ['a', 'flat'], desc)
    assert matrix.standardized.columns.tolist() == ['a']
    assert len(matrix.standardized) == 4
    assert matrix.excluded_features.feature.tolist() == ['flat']


def test_invalid_selection_and_missing_source_provenance():
    df, desc = fixture()
    for selected in ([], ['a', 'a'], ['canonical_batch_id'], ['source_row_id']):
        with pytest.raises(ValueError):
            prepare_matrix(df, selected, desc)
    with pytest.raises(ValueError):
        prepare_matrix(df, ['a'], desc[desc.feature != 'a'])
    with pytest.raises(ValueError):
        prepare_matrix(pd.concat([df, df.iloc[:1]]), ['a'], desc)


def test_signal_summaries_skip_nonfinite_and_sample_std():
    frame = pd.DataFrame({'canonical_batch_id': [2, 1, 2, 1], 'signal': [np.nan, 2., 5., 4.]})
    result = signal_features(frame, ['signal'], ['mean', 'std'])
    assert result.canonical_batch_id.tolist() == [1, 2]
    assert result.loc[0, 'signal::signal::mean'] == 3
    assert result.loc[1, 'signal::signal::mean'] == 5
    assert result.loc[0, 'signal::signal::std'] == pytest.approx(np.sqrt(2))
    assert np.isnan(result.loc[1, 'signal::signal::std'])


def test_optional_signal_merges_by_identity_not_position():
    df, desc = fixture()
    sm = pd.DataFrame({'canonical_batch_id': [4, 3, 2, 1], 'signal::x::mean': [4., 3., 2., 1.]})
    extended = pd.concat([desc, pd.DataFrame([{'feature': 'signal::x::mean', 'feature_type': 'Signal summary', 'unit_status': 'UNVERIFIED'}])], ignore_index=True)
    result = prepare_matrix(df, ['a', 'signal::x::mean'], extended, sm)
    assert result.raw.loc[1, 'signal::x::mean'] == 1
    assert result.raw.loc[4, 'signal::x::mean'] == 4


def test_pca_known_reference_and_svd_reconstruction():
    df, desc = fixture()
    z = prepare_matrix(df, ['a', 'b'], desc).standardized
    out = pca(z)
    assert out['explained_variance'].iloc[0] == pytest.approx(1)
    assert out['explained_variance'].iloc[1] == pytest.approx(0, abs=1e-25)
    assert out['rank'] == 1
    np.testing.assert_allclose(out['scores'].to_numpy() @ out['loadings'].to_numpy().T, z.to_numpy(), atol=1e-12)
    assert out['loadings'].iloc[np.argmax(abs(out['loadings'].iloc[:, 0])), 0] > 0
    np.testing.assert_allclose(out['loadings'].to_numpy().T @ out['loadings'].to_numpy(), np.eye(2), atol=1e-12)
    assert pca(z)['scores'].equals(out['scores'])


def test_pca_one_feature_and_insufficient():
    df, desc = fixture()
    z = prepare_matrix(df, ['a'], desc).standardized
    assert pca(z)['scores'].shape == (4, 1)
    with pytest.raises(ValueError):
        pca(z.iloc[:1])
    with pytest.raises(ValueError):
        pca(z.iloc[:, :0])


def test_neighbors_full_space_sorted_ties_and_exclude_self():
    z = pd.DataFrame({'x': [0., 1., -1., 3.], 'y': [0., 0., 0., 4.]}, index=[10, 3, 2, 6])
    out = nearest(z, 10)
    assert out.canonical_batch_id.tolist() == [2, 3, 6]
    assert out.distance.tolist() == pytest.approx([1., 1., 5.])
    diff = feature_differences(z, 10, [3, 6])
    assert diff.loc[6, 'y'] == 4
    with pytest.raises(ValueError):
        nearest(z, 77)
    with pytest.raises(ValueError):
        feature_differences(z, 10, [77])


def test_ward_hierarchy_exact_linkage_and_cluster_membership():
    z = pd.DataFrame({'x': [0., 1., 9., 10.], 'y': [0., 0., 0., 0.]}, index=[4, 1, 3, 2])
    result = hierarchy(z)
    expected = linkage(pdist(z.sort_index().to_numpy()), method='ward', optimal_ordering=True)
    np.testing.assert_allclose(result['linkage'], expected)
    assert sorted(result['order']) == [1, 2, 3, 4]
    memberships = clusters(result, 2).set_index('canonical_batch_id')
    assert memberships.loc[1, 'exploratory_cluster'] == memberships.loc[4, 'exploratory_cluster']
    assert memberships.loc[2, 'exploratory_cluster'] == memberships.loc[3, 'exploratory_cluster']
    assert memberships.loc[1, 'exploratory_cluster'] != memberships.loc[2, 'exploratory_cluster']
    with pytest.raises(ValueError):
        hierarchy(z.iloc[:1])
    with pytest.raises(ValueError):
        clusters(result, 5)


def test_correlation_flag_not_silent_drop():
    df, desc = fixture()
    z = prepare_matrix(df, ['a', 'b'], desc).standardized
    rows = correlations(z)
    assert len(rows) == 1
    assert rows.iloc[0].pearson_r == pytest.approx(1)
    assert z.shape[1] == 2


def test_feature_source_outcome_opt_in_only():
    df, desc = fixture()
    matrix = prepare_matrix(df, ['a'], desc)
    assert 'source_outcome' not in matrix.standardized
    matrix = prepare_matrix(df, ['a', 'source_outcome'], desc)
    assert 'source_outcome' in matrix.standardized
    assert matrix.metadata.set_index('feature').loc['source_outcome', 'feature_type'] == 'Source-reported outcome'
