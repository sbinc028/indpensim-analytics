"""RC1 independent full-fleet numerical references and deterministic stress cases.

References use original source CSV, NumPy covariance/eigendecomposition, SciPy
Ward linkage on *observations* rather than production's precomputed pdist,
and explicit per-batch series logic rather than production's KPI aggregator.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import linkage, cut_tree, cophenet

from src.analytics import METRICS, calculate_kpis, export_csv
from src.ingest import transform
from src.multivariate import DEFAULT_FEATURES, prepare_matrix, pca, nearest, hierarchy, clusters

ROOT = Path(__file__).resolve().parents[1]
ABS = 1e-8
REL = 1e-10


@pytest.fixture(scope='module')
def fleet():
    raw = pd.read_csv(ROOT/'data/batches.csv')
    source_stats = pd.read_csv(ROOT/'data/statistics.csv')
    times = raw['Time (h)'].to_numpy()
    # Independent boundary reconstruction from the original ordered samples.
    reset_indices = np.flatnonzero(times[1:] < times[:-1]) + 1
    bounds = np.r_[0, reset_indices, len(times)]
    frames = {i+1: raw.iloc[bounds[i]:bounds[i+1]] for i in range(len(bounds)-1)}
    obs, meta = transform(raw, source_stats)
    actual, coverage = calculate_kpis(obs, meta)
    return raw, source_stats, obs, meta, actual.set_index('canonical_batch_id'), coverage, frames


def _reference_kpis(frame, stat):
    """One independent explicit per-batch reference; no production KPI calls."""
    result = {'observation_count': len(frame)}
    t = frame['Time (h)'].to_numpy(dtype=float)
    finite_time = t[np.isfinite(t)]
    result['duration_hours'] = (np.max(finite_time)-np.min(finite_time)) if len(finite_time)>=2 else np.nan
    for key, (_, source, operation) in METRICS.items():
        if operation in ('duration', 'count'):
            continue
        if operation == 'source':
            result[key] = float(stat[source])
            continue
        vals = frame[source].to_numpy(dtype=float)
        valid = vals[np.isfinite(vals)]
        if operation == 'max':
            result[key] = max(valid) if len(valid) else np.nan
        elif operation == 'mean':
            result[key] = float(np.sum(valid, dtype=np.float64)/len(valid)) if len(valid) else np.nan
        elif operation == 'final':
            # Source chronology is ascending in the fleet; use an independent
            # lexicographic time/source-row sort to enforce the documented rule.
            candidates = np.flatnonzero(np.isfinite(vals) & np.isfinite(t))
            if not len(candidates):
                result[key] = np.nan
            else:
                pos = candidates[np.lexsort((candidates, t[candidates]))[-1]]
                result[key] = vals[pos]
    return result


def test_rc1_source_manifest_and_unmodified_parquet_hashes(fleet):
    raw, stats, obs, meta, actual, coverage, frames = fleet
    manifest = json.loads((ROOT/'output/manifest.json').read_text())
    assert len(raw) == len(obs) == manifest['source']['batches']['rows'] == manifest['outputs']['observations']['rows'] == 113935
    assert len(stats) == len(meta) == len(frames) == manifest['canonical_batch_count'] == 100
    for category, files in (('source', {'batches': ROOT/'data/batches.csv', 'statistics': ROOT/'data/statistics.csv'}),
                            ('outputs', {'observations': ROOT/'output/observations.parquet', 'batches': ROOT/'output/batches.parquet'})):
        for name, path in files.items():
            with path.open('rb') as handle:
                digest = hashlib.file_digest(handle, 'sha256').hexdigest()
            assert digest == manifest[category][name]['sha256'], (category, name)
    assert manifest['source_data_mutated'] is False
    assert obs.source_row_id.to_numpy().tolist() == list(range(len(raw)))
    pd.testing.assert_frame_equal(raw, obs[raw.columns])
    assert obs.canonical_batch_id.to_numpy().tolist() == [k for k,f in frames.items() for _ in range(len(f))]
    for bid, frame in frames.items():
        row = meta.loc[meta.canonical_batch_id == bid].iloc[0]
        assert row.observation_count == len(frame)
        assert row.source_row_start == obs.loc[obs.canonical_batch_id == bid, 'source_row_id'].min()
    assert set(stats['Batch ref']) == set(frames)


def test_rc1_all_1100_kpi_values_against_source_csv(fleet):
    _, stats, _, _, actual, coverage, frames = fleet
    stats_by_id = stats.set_index('Batch ref')
    assert set(actual.index) == set(frames) == set(range(1, 101))
    assert actual.shape[1] == len(METRICS) == 11
    assert len(coverage) == 1100
    for bid, frame in frames.items():
        reference = _reference_kpis(frame, stats_by_id.loc[bid])
        for key, value in reference.items():
            np.testing.assert_allclose(float(actual.loc[bid, key]), value, atol=ABS, rtol=REL,
                                       err_msg=f'batch={bid}, KPI={key}', equal_nan=True)
        details = coverage.loc[coverage.canonical_batch_id == bid].set_index('kpi')
        for key, (_, column, operation) in METRICS.items():
            expected_n = (1 if operation == 'source' and np.isfinite(float(stats_by_id.loc[bid, column]))
                          else len(frame) if operation == 'count'
                          else int(np.isfinite(frame['Time (h)'] if operation == 'duration' else frame[column]).sum()))
            assert details.loc[key, 'valid_count'] == expected_n, (bid, key)
            if operation in ('max','final','mean','duration'):
                assert details.loc[key, 'eligible_count'] == len(frame)
                assert details.loc[key, 'coverage_pct'] == pytest.approx(100*expected_n/len(frame))


def _default_matrix(actual):
    df = actual.reset_index()
    desc = pd.DataFrame({'feature': list(DEFAULT_FEATURES), 'unit_status': ['UNVERIFIED']*len(DEFAULT_FEATURES)})
    result = prepare_matrix(df, list(DEFAULT_FEATURES), desc)
    return result


def test_rc1_full_fleet_zscores_against_numpy_reference(fleet):
    matrix = _default_matrix(fleet[4])
    source = matrix.raw.to_numpy(dtype=float)
    expected_mask = np.isfinite(source).all(axis=1)
    expected = source[expected_mask]
    nonconstant = np.ptp(expected, axis=0) > 0
    expected = expected[:, nonconstant]
    baseline = (expected - np.mean(expected, axis=0)) / np.std(expected, axis=0, ddof=0)
    np.testing.assert_allclose(matrix.standardized.to_numpy(), baseline, rtol=REL, atol=ABS)
    assert list(matrix.standardized.index) == list(matrix.raw.index[expected_mask])
    assert matrix.standardized.shape[0] == 100
    assert np.all(np.isfinite(matrix.standardized.to_numpy()))


def test_rc1_full_fleet_pca_covariance_eigen_reference(fleet):
    z = _default_matrix(fleet[4]).standardized
    x = z.to_numpy(dtype=float)
    actual = pca(z)
    # Eigh of an independently formed sample covariance, not SVD of x.
    cov = (x.T @ x)/(len(x)-1)
    eigvals, eigvecs = np.linalg.eigh(cov)
    idx = np.argsort(eigvals)[::-1]
    eigvals, eigvecs = eigvals[idx], eigvecs[:, idx]
    np.testing.assert_allclose(actual['eigenvalues'].to_numpy(), eigvals,
                               rtol=1e-8, atol=1e-11)
    np.testing.assert_allclose(actual['explained_variance'].to_numpy(), eigvals/eigvals.sum(),
                               rtol=1e-8, atol=1e-11)
    scores = actual['scores'].to_numpy()
    loadings = actual['loadings'].to_numpy()
    np.testing.assert_allclose(scores, x @ loadings, rtol=1e-8, atol=1e-9)
    np.testing.assert_allclose(scores @ loadings.T, x, rtol=1e-8, atol=1e-9)
    np.testing.assert_allclose(loadings.T@loadings, np.eye(len(eigvals)), atol=1e-10)
    for j in range(len(eigvals)):
        if j and abs(eigvals[j]-eigvals[j-1]) <= 1e-10:
            # Degenerate subspaces are not component-identifiable.
            continue
        np.testing.assert_allclose(np.outer(loadings[:,j],loadings[:,j]),
                                   np.outer(eigvecs[:,j],eigvecs[:,j]), atol=1e-7)
    assert actual['scores'].index.equals(z.index)
    assert actual['loadings'].index.equals(z.columns)


def test_rc1_full_fleet_similarity_against_numpy_broadcasting(fleet):
    z = _default_matrix(fleet[4]).standardized
    x = z.to_numpy(dtype=float)
    distances = np.linalg.norm(x[:,None,:]-x[None,:,:],axis=2)
    np.testing.assert_allclose(distances, distances.T, atol=1e-12)
    np.testing.assert_allclose(np.diag(distances), 0, atol=1e-12)
    for row, bid in enumerate(z.index):
        actual = nearest(z, bid)
        expected = sorted(((float(distances[row,j]), int(other)) for j,other in enumerate(z.index) if other != bid))
        assert actual.canonical_batch_id.tolist() == [other for _,other in expected]
        np.testing.assert_allclose(actual.distance.to_numpy(), [d for d,_ in expected], atol=1e-10, rtol=1e-10)


def test_rc1_full_fleet_ward_reference_and_memberships(fleet):
    z = _default_matrix(fleet[4]).standardized
    x = z.sort_index().to_numpy()
    reference = linkage(x, method='ward', metric='euclidean', optimal_ordering=True)
    actual = hierarchy(z)
    # Linkage distance/relationships; children labels are stable absent ties.
    np.testing.assert_allclose(actual['linkage'][:,2:], reference[:,2:], atol=1e-9, rtol=1e-9)
    assert sorted(actual['order']) == sorted(z.index)
    # Dendrogram leaf flipping is not a scientific difference.
    np.testing.assert_allclose(cophenet(actual['linkage']), cophenet(reference), atol=1e-8)
    for count in (1, 2, 3, 5, 10, 100):
        ref_labels = cut_tree(reference, n_clusters=count).ravel()
        own = clusters(actual, count).set_index('canonical_batch_id').loc[z.sort_index().index]
        labels = own.exploratory_cluster.to_numpy()
        assert len(own) == 100
        assert len(set(labels)) == count
        np.testing.assert_array_equal(labels[:,None]==labels[None,:], ref_labels[:,None]==ref_labels[None,:])


def test_rc1_synthetic_hand_calculated_eigen_and_distance():
    # Four corners: exact two independent principal directions and geometric distances.
    z = pd.DataFrame({'x': [-2.,-2.,2.,2.], 'y':[-1.,1.,-1.,1.]}, index=[1,2,3,4])
    actual = pca(z)
    assert actual['eigenvalues'].iloc[0] == pytest.approx(16/3)
    assert actual['eigenvalues'].iloc[1] == pytest.approx(4/3)
    assert actual['explained_variance'].iloc[0] == pytest.approx(.8)
    nearest_values = nearest(z, 1)
    assert nearest_values.canonical_batch_id.tolist() == [2,3,4]
    np.testing.assert_allclose(nearest_values.distance.to_numpy(), [2,4,np.sqrt(20)])
    assert len(set(clusters(hierarchy(z), 2).exploratory_cluster)) == 2


def test_rc1_synthetic_nan_constant_invalid_and_exports():
    source = pd.DataFrame({'canonical_batch_id':[5,2,1,4,3],
                           'a':[3.,np.nan,1.,np.inf,2.],
                           'flat':[7.]*5, 'empty':[np.nan]*5})
    desc = pd.DataFrame({'feature':['a','flat','empty']})
    matrix = prepare_matrix(source, ['a','flat','empty'], desc)
    assert matrix.standardized.index.tolist() == [1,3,5]
    assert matrix.standardized.columns.tolist() == ['a']
    assert set(matrix.excluded_features.feature) == {'flat','empty'}
    for selection in ([], ['a','a'], ['missing'], ['canonical_batch_id']):
        with pytest.raises(ValueError): prepare_matrix(source, selection, desc)
    with pytest.raises(ValueError): nearest(matrix.standardized, 999)
    with pytest.raises(ValueError): hierarchy(matrix.standardized.iloc[:1])
    with pytest.raises(ValueError): clusters(hierarchy(matrix.standardized), 4)
    csv = export_csv(pd.DataFrame({'canonical_batch_id':[1,2], 'test':[np.nan,1.2345678901234567]})).decode()
    parsed = pd.read_csv(__import__('io').StringIO(csv))
    assert pd.isna(parsed.loc[0,'test'])
    assert parsed.loc[1,'test'] == pytest.approx(1.2345678901234567)


def test_rc1_optional_parquet_source_values_against_csv(fleet):
    pytest.importorskip('pyarrow')
    obs, meta = fleet[2], fleet[3]
    from_file = pd.read_parquet(ROOT/'output/observations.parquet')
    from_meta = pd.read_parquet(ROOT/'output/batches.parquet')
    pd.testing.assert_frame_equal(from_file, obs, check_dtype=False)
    pd.testing.assert_frame_equal(from_meta, meta, check_dtype=False)


def test_rc1_metadata_provenance_and_no_unit_promotion():
    meta = pd.read_csv(ROOT/'data/variable_metadata.csv')
    assert len(meta) == 45
    assert not meta[['source_table','source_column']].duplicated().any()
    assert meta[['source_table','source_column','display_name','verification_status']].notna().all().all()
    assert set(meta.verification_status) <= {'VERIFIED','PROVISIONAL','UNVERIFIED'}
    # A header-derived label does not authorize a verified display unit.
    assert meta.loc[(meta.verification_status == 'UNVERIFIED') & (meta.unit_kind == 'physical'), 'unit_display'].isna().all()
    assert meta.verification_status.value_counts().to_dict() == {'VERIFIED':21, 'UNVERIFIED':14, 'PROVISIONAL':10}
    assert meta.loc[meta.verification_status == 'PROVISIONAL', 'unit_evidence'].notna().all()


def test_rc1_synthetic_irregular_time_nulls_duplicate_keys_and_identical_profiles():
    times = pd.Series([0., .15, .9, .0, .7, 1.5])
    # Only a decrease begins a new batch, irrespective of step width.
    from src.validate_data import reconstruct_batches
    assert reconstruct_batches(times).tolist() == [1,1,1,2,2,2]
    df = pd.DataFrame({'canonical_batch_id':[1,2,3], 'a':[9.,9.,9.], 'b':[2.,2.,2.]})
    desc = pd.DataFrame({'feature':['a','b']})
    result = prepare_matrix(df, ['a','b'], desc)
    assert result.standardized.shape[1] == 0
    with pytest.raises(ValueError): pca(result.standardized)
    with pytest.raises(ValueError): hierarchy(result.standardized)
    with pytest.raises(ValueError): prepare_matrix(pd.concat([df,df.iloc[:1]]), ['a'], desc)
    # Finite extreme values should not be silently mapped to missing values.
    extreme = pd.DataFrame({'canonical_batch_id':[1,2,3], 'a':[-1e100,0.,1e100]})
    matrix = prepare_matrix(extreme, ['a'], pd.DataFrame({'feature':['a']}))
    assert matrix.standardized.shape == (3,1)
    assert np.isfinite(matrix.standardized.to_numpy()).all()
    z = pd.DataFrame({'x':[0.,0.,1.,1.], 'y':[0.,0.,1.,1.]}, index=[1,2,3,4])
    assert nearest(z, 1).iloc[0].canonical_batch_id == 2
    assert len(set(clusters(hierarchy(z), 2).exploratory_cluster)) == 2


def test_rc1_plot_alignment_and_original_values(fleet):
    from src.multivariate_plots import clustering_figures
    z = _default_matrix(fleet[4]).standardized
    tree, heat = clustering_figures(z, hierarchy(z), primary=1, inspected=2)
    assert len(tree.data) == 99
    expected = z.loc[hierarchy(z)['order']].T.to_numpy()
    np.testing.assert_array_equal(np.asarray(heat.data[0].z), expected)
    assert len(heat.data[0].x) == 100
    assert tree.layout.xaxis.ticktext == heat.layout.xaxis.ticktext
    assert any(' P' in str(t) for t in heat.layout.xaxis.ticktext)
    assert any(' I' in str(t) for t in heat.layout.xaxis.ticktext)
