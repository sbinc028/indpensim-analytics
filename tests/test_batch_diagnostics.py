import io

import numpy as np
import pandas as pd
import pytest

from src.batch_diagnostics import (comparison_table, diagnostics_export, full_precision_csv,
                                   process_kpi_pairs, rank_batches, signal_summaries)
from src.kpi_relationships import correlation_statistics


@pytest.fixture
def sample():
    kpis = pd.DataFrame({'canonical_batch_id': [1, 2, 3],
                         'peak_penicillin': [0., 1.2345678901234567, np.nan],
                         'yield_total': [0., 0., np.inf]})
    records = []
    for b in (1, 2, 3):
        for k in ('peak_penicillin', 'yield_total'):
            records.append({'canonical_batch_id': b, 'kpi': k, 'valid_count': 5,
                            'eligible_count': 10, 'coverage_pct': 50.,
                            'source_column': k, 'source_table': 'observations'})
    metadata = pd.DataFrame({'source_column': ['fake'], 'verification_status': ['UNVERIFIED']})
    return kpis, pd.DataFrame(records), metadata


def test_comparison_deduplicates_and_zero_median(sample):
    kpis, coverage, metadata = sample
    result = comparison_table(kpis, coverage, [1, 2], ['yield_total', 'peak_penicillin'], metadata, 1, 2)
    assert len(result) == 4
    assert result.loc[result.KPI == 'yield_total', 'Difference (%)'].isna().all()
    assert result['Batch ID'].tolist() == [1, 1, 2, 2]
    assert result.iloc[0]['Role'] == 'Primary'
    with pytest.raises(ValueError):
        comparison_table(kpis, coverage, [1, 1], ['yield_total'], metadata, 1)
    with pytest.raises(ValueError):
        comparison_table(kpis, coverage, [1], ['yield_total'], metadata, 1)


def test_rank_missing_last_and_precision(sample):
    kpis, coverage, metadata = sample
    ranked = rank_batches(kpis, coverage, 'peak_penicillin', metadata, 1, 2, False)
    assert ranked['Batch ID'].tolist() == [2, 1, 3]
    assert pd.isna(ranked.iloc[-1]['KPI value'])
    exported = pd.read_csv(io.BytesIO(full_precision_csv(ranked)))
    assert np.isclose(exported.iloc[0]['KPI value'], 1.2345678901234567)
    assert 'Role' in exported


def test_signal_finite_and_final_source_time_order():
    observations = pd.DataFrame({'canonical_batch_id': [1, 1, 1, 1, 2],
                                 'source_row_id': [1, 2, 3, 4, 5],
                                 'batch_elapsed_hours': [10, 9, 12, 11, 0],
                                 'signal': [7, 6, np.inf, 8, np.nan]})
    assert signal_summaries(observations, 'signal', 'mean').iloc[0].signal_summary == 7
    assert signal_summaries(observations, 'signal', 'min').iloc[0].signal_summary == 6
    assert signal_summaries(observations, 'signal', 'max').iloc[0].signal_summary == 8
    final = signal_summaries(observations, 'signal', 'final')
    assert final.iloc[0].signal_summary == 8
    assert final.iloc[0].valid_count == 3
    assert final.iloc[0].coverage_pct == 75
    assert pd.isna(final.iloc[1].signal_summary)
    with pytest.raises(ValueError):
        signal_summaries(pd.concat([observations, observations.iloc[:1]]), 'signal', 'final')


def test_pairs_correlation_and_export(sample):
    kpis, _, _ = sample
    observations = pd.DataFrame({'canonical_batch_id': [1, 2, 3], 'source_row_id': [1, 2, 3],
                                 'batch_elapsed_hours': [1, 1, 1], 'signal': [1., 2., 3.]})
    summaries = signal_summaries(observations, 'signal', 'mean')
    pairs = process_kpi_pairs(summaries, kpis, 'peak_penicillin')
    assert pairs.canonical_batch_id.tolist() == [1, 2]
    assert correlation_statistics(pairs, 'signal_summary', 'peak_penicillin')['pearson'] == pytest.approx(1.)
    metadata = pd.DataFrame({'source_column': ['signal'], 'verification_status': ['UNVERIFIED'],
                             'unit_kind': ['physical'], 'unit_display': [''],
                             'unit_header_unverified': ['foo'], 'source_table': ['observations']})
    out = pd.read_csv(io.BytesIO(diagnostics_export(pairs, 'signal', 'mean', 'peak_penicillin', metadata)))
    assert len(out) == 2
    assert out.signal_unit.tolist() == ['Unit unverified'] * 2
    assert out['valid_sample_count'].tolist() == [1, 1]
    assert out['kpi_source_column'].nunique() == 1


def test_constant_and_single_pair(sample):
    kpis, _, _ = sample
    fixed = pd.DataFrame({'canonical_batch_id': [1, 2], 'signal_summary': [0., 0.],
                          'valid_count': [1, 1], 'eligible_count': [1, 1], 'coverage_pct': [100, 100]})
    pairs = process_kpi_pairs(fixed, kpis, 'peak_penicillin')
    assert correlation_statistics(pairs, 'signal_summary', 'peak_penicillin')['pearson'] is None
    assert correlation_statistics(pairs.iloc[:1], 'signal_summary', 'peak_penicillin')['spearman'] is None
