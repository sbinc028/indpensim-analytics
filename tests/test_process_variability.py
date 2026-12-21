import numpy as np
import pandas as pd
import pytest

from src.process_variability import phase_summaries, within_batch, between_batch, exact_time_envelope


def sample():
    return pd.DataFrame({'canonical_batch_id': [1, 1, 1, 1, 2, 2, 2],
      'source_row_id': list(range(7)), 'batch_elapsed_hours': [0, 1, 2, 3, 0, 1, 2],
      'signal': [1, 2, np.nan, 4, 3, 5, np.inf]})


def test_phase_boundaries_coverage_and_final():
    result = phase_summaries(sample(), 'signal')
    b1 = result.loc[result.canonical_batch_id == 1].set_index('phase')
    assert b1.loc['Early', 'valid_count'] == 1
    assert b1.loc['Middle', 'valid_count'] == 1
    assert b1.loc['Late', 'valid_count'] == 1
    assert b1.loc['Late', 'final'] == 4
    assert b1.loc['Late', 'coverage_pct'] == 50
    assert len(result) == 6


def test_zero_duration_and_invalid_boundary():
    frame = sample().iloc[[0]].copy()
    result = phase_summaries(frame, 'signal')
    assert result.valid_count.tolist() == [1, 0, 0]
    with pytest.raises(ValueError):
        phase_summaries(frame, 'signal', (0.8, 0.2))


def test_variability_separates_replicates():
    within = within_batch(sample(), 'signal')
    assert within.loc[within.canonical_batch_id == 1, 'valid_count'].iloc[0] == 3
    assert within.loc[within.canonical_batch_id == 2, 'sample_sd'].iloc[0] == pytest.approx(np.sqrt(2))
    overall = between_batch(within)
    assert overall['valid_batch_count'] == 2
    assert overall['median'] == pytest.approx((7 / 3 + 4) / 2)


def test_constant_and_zero_reference():
    f = sample().iloc[:3].copy()
    f['signal'] = 0
    w = within_batch(f, 'signal')
    assert w.sample_sd.iloc[0] == 0
    assert np.isnan(w.cv_pct.iloc[0])
    assert np.isnan(between_batch(w)['sample_sd'])


def test_exact_grid_no_interpolation_and_exclusion():
    env = exact_time_envelope(sample(), 'signal')
    assert env.batch_elapsed_hours.tolist() == [0, 1, 3]
    assert env.batch_count.tolist() == [2, 2, 1]
    assert env.loc[env.batch_elapsed_hours == 0, 'median'].iloc[0] == 2
    excluded = exact_time_envelope(sample(), 'signal', excluded_batch=1)
    assert excluded.batch_count.tolist() == [1, 1]
    with pytest.raises(ValueError):
        exact_time_envelope(pd.concat([sample(), sample().iloc[[0]]]), 'signal')
