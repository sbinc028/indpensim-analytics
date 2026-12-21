"""V0.4 numerical / missing-data / source-provenance tests, no DuckDB required."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from analytics import METRICS, SIGNALS, calculate_kpis, fleet_comparison, export_csv
from historian import unit_label
from query import get_variable_metadata


def fixture_data():
    columns = {name: [np.nan, np.nan, np.nan, np.nan] for name in SIGNALS}
    columns.update({'canonical_batch_id': [1, 1, 1, 2], 'source_row_id': [4, 5, 6, 7],
                    'batch_elapsed_hours': [0.0, 0.2, 0.2, 0.0],
                    'pH(pH:pH)': [6.4, np.nan, 6.6, np.nan],
                    'Penicillin concentration(P:g/L)': [1., 2., 3., np.nan],
                    'Vessel Volume(V:L)': [10., np.nan, 20., np.nan],
                    'Temperature(T:K)': [300., 302., np.nan, np.nan],
                    'Offline Biomass concentratio(X_offline:X(g L^{-1}))': [np.nan, 4., np.nan, np.nan]})
    obs = pd.DataFrame(columns).iloc[[2, 0, 3, 1]].reset_index(drop=True)
    source = {'canonical_batch_id': [1, 2],
              'Penicllin_yield_total (kg)': [1200000., np.nan],
              'Penicllin_harvested_during_batch(kg)': [400000., np.nan],
              'Penicllin_harvested_end_of_batch (kg)': [800000., np.nan]}
    return obs, pd.DataFrame(source)


def test_all_11_kpis_ties_nulls_and_original_yield():
    obs, batches = fixture_data()
    k, details = calculate_kpis(obs, batches)
    assert list(k.canonical_batch_id) == [1, 2]
    assert len(METRICS) == 11
    assert k.loc[0, 'duration_hours'] == pytest.approx(0.2)
    assert k.loc[0, 'observation_count'] == 3
    assert k.loc[0, 'peak_penicillin'] == 3
    assert k.loc[0, 'final_penicillin'] == 3  # tie => higher source_row_id
    assert k.loc[0, 'final_volume'] == 20
    assert k.loc[0, 'mean_ph'] == pytest.approx(6.5)
    assert k.loc[0, 'mean_temperature'] == 301
    assert k.loc[0, 'peak_biomass'] == 4
    assert k.loc[0, 'yield_total'] == 1200000
    assert k.loc[0, 'harvest_during'] == 400000
    assert k.loc[0, 'harvest_end'] == 800000
    assert pd.isna(k.loc[1, 'mean_ph'])
    assert pd.isna(k.loc[1, 'final_volume'])
    p = details.loc[(details.canonical_batch_id == 1) & (details.kpi == 'mean_ph')].iloc[0]
    assert (p.valid_count, p.eligible_count, p.coverage_pct) == (2, 3, pytest.approx(200 / 3))
    f = details.loc[(details.canonical_batch_id == 1) & (details.kpi == 'final_penicillin')].iloc[0]
    assert f.final_elapsed_hours == 0.2
    y = details.loc[(details.canonical_batch_id == 1) & (details.kpi == 'yield_total')].iloc[0]
    assert y.source_available and pd.isna(y.coverage_pct)
    assert len(details) == 22


def test_empty_series_and_zero_denominator():
    obs, batches = fixture_data()
    k, detail = calculate_kpis(obs.iloc[:0], batches)
    assert k.loc[0, 'observation_count'] == 0
    assert pd.isna(k.loc[0, 'duration_hours'])
    row = detail.loc[(detail.canonical_batch_id == 1) & (detail.kpi == 'mean_ph')].iloc[0]
    assert row.eligible_count == 0 and pd.isna(row.coverage_pct)


def test_population_median_and_zero_median():
    k = pd.DataFrame({'canonical_batch_id': [1, 2, 3], 'mean_ph': [-2., 0., 2.],
                      'yield_total': [1., np.nan, 5.]})
    a = fleet_comparison(k, 3, 'yield_total')
    assert a == {'selected': 5., 'median': 3., 'delta': 2., 'percent_delta': pytest.approx(200/3),
                 'population_count': 2}
    b = fleet_comparison(k, 1, 'mean_ph')
    assert b['median'] == 0 and b['percent_delta'] is None
    with pytest.raises(ValueError):
        fleet_comparison(k, 99, 'mean_ph')


def test_unknown_batch_duplicates_rejected():
    obs, batches = fixture_data()
    with pytest.raises(ValueError):
        calculate_kpis(obs, pd.concat([batches, batches.iloc[[0]]]))
    with pytest.raises(ValueError):
        calculate_kpis(obs.assign(canonical_batch_id=999), batches)


def test_metadata_classification_and_unit_gates():
    path = Path(__file__).resolve().parents[1] / 'data' / 'variable_metadata.csv'
    md = get_variable_metadata(path)
    assert len(md) == 45 and set(md.unit_kind).issubset({'physical', 'dimensionless', 'categorical', 'identifier'})
    ph = md.loc[md.source_column == 'pH(pH:pH)'].iloc[0]
    aeration = md.loc[md.source_column == 'Aeration rate(Fg:L/h)'].iloc[0]
    assert ph.unit_kind == 'dimensionless' and unit_label(ph) == 'pH'
    assert unit_label(aeration) == 'Unit unverified'
    assert unit_label(md.loc[md.source_column == 'Temperature(T:K)'].iloc[0]) == 'K'


def test_export_preserves_values_and_nulls():
    obs, batches = fixture_data()
    k, _ = calculate_kpis(obs, batches)
    loaded = pd.read_csv(__import__('io').BytesIO(export_csv(k)))
    assert loaded.loc[0, 'yield_total'] == 1200000
    assert pd.isna(loaded.loc[1, 'yield_total'])


def test_actual_csv_reconstructed_batch_count_and_source_stats():
    """Uses bundled source files, independent of optional Parquet engines."""
    root = Path(__file__).resolve().parents[1]
    stats = pd.read_csv(root / 'data/statistics.csv')
    raw = pd.read_csv(root / 'data/batches.csv', usecols=['Time (h)'])
    batch_id = raw['Time (h)'].diff().lt(0).cumsum().add(1)
    assert len(stats) == batch_id.nunique() == 100
    assert len(raw) == 113935
    assert stats['Batch ref'].tolist() == list(range(1, 101))
