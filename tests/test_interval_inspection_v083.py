"""Targeted no-imputation, interval geometry, coverage, and state tests."""
import numpy as np
import pandas as pd
import pytest
from src.interval_inspection import interval_summary, selection_bounds
from src.interaction import inspect, valid_inspection


def observations():
    return pd.DataFrame({'batch_elapsed_hours': [0, 1, 1, 2, 3, 4],
                         'source_row_id': [10, 11, 12, 13, 14, 15],
                         'signal': [1., 2., 4., np.nan, np.inf, 8.]})


def test_inclusive_duplicates_and_count_coverage():
    report = interval_summary(observations(), 'signal', 1, 3)
    assert report['duration'] == 2
    assert report['eligible_count'] == 4
    assert report['valid_count'] == 2
    assert report['coverage_pct'] == 50
    assert report['first'] == 2 and report['last'] == 4
    assert report['first_time'] == 1 and report['last_time'] == 1
    assert report['mean'] == 3 and report['minimum'] == 2
    assert report['maximum'] == 4 and report['range'] == 2
    assert report['sample_sd'] == pytest.approx(2**0.5)


def test_empty_and_single_sample():
    report = interval_summary(observations(), 'signal', 2, 3)
    assert report['valid_count'] == 0
    assert report['eligible_count'] == 2
    assert report['sample_sd'] is None
    only = interval_summary(observations(), 'signal', 0, 0)
    assert only['valid_count'] == 1 and only['sample_sd'] is None
    assert only['first'] == only['last'] == 1


def test_full_batch_time_order():
    report = interval_summary(observations().sample(frac=1, random_state=1), 'signal', 0, 4)
    assert report['valid_count'] == 4
    assert report['first'] == 1 and report['last'] == 8
    assert report['mean'] == pytest.approx(3.75)
    assert report['coverage_pct'] == pytest.approx(100*4/6)


def test_selection_boxes_are_required_not_point_envelopes():
    assert selection_bounds({'selection': {'points': [{'x': 1}, {'x': 2}]}}) is None
    assert selection_bounds({'selection': {'box': [{'x': [3, 1], 'y': [0, 1]}]}}) == (1, 3)
    assert selection_bounds({'selection': {'box': [{'x': [1, 2]}, {'x': [3, 4]}]}}) is None
    assert selection_bounds({'selection': {'box': [{'x': [float('nan'), 2]}]}}) is None


def test_interval_pin_and_validation():
    item = inspect(None, 'interval', batch_id=1, signal='signal', start=0., end=4.)
    assert valid_inspection(item, [1], signal_names=['signal'])
    item['pinned'] = True
    assert inspect(item, 'batch', batch_id=1) == item
    assert not valid_inspection(item, [2], signal_names=['signal'])
