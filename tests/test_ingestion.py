"""V0.2 transform tests independent of optional Parquet engine."""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from ingest import sha256, transform, run
from validate_data import TIME, ROW_FAULT, STATS_ID, STATS_FLAG


def sample():
    raw = pd.DataFrame({TIME:[.2,.4,.2,.4],ROW_FAULT:[0,0,1,0],
                        'Batch ID':[0.,0.,0.,0.], 'Fault flag':[0.,0.,0.,0.],
                        'sparse':[np.nan,5.,np.nan,9.]})
    stats = pd.DataFrame({STATS_ID:[1,2], STATS_FLAG:[0,1],
                          'harvest_1':[1.,2.], 'harvest_2':[3.,4.], 'total':[4.,6.]})
    return raw,stats


def test_transform_preserves_all_original_values_and_missingness():
    raw,stats=sample()
    records, meta=transform(raw,stats)
    pd.testing.assert_frame_equal(raw,records[raw.columns]); assert records['sparse'].isna().sum()==2
    assert records.source_row_id.tolist()==[0,1,2,3]
    assert records.canonical_batch_id.tolist()==[1,1,2,2]
    assert meta.observation_count.tolist()==[2,2]
    assert meta[STATS_FLAG].tolist()==[0,1]


def test_transform_is_deterministic_and_does_not_modify_source():
    raw,stats=sample(); before=raw.copy(deep=True)
    a,b=transform(raw,stats); c,d=transform(raw,stats)
    pd.testing.assert_frame_equal(a,c);pd.testing.assert_frame_equal(b,d)
    pd.testing.assert_frame_equal(raw,before)


def test_bad_batch_alignment_fails():
    raw,stats=sample();stats.loc[1,STATS_ID]=3
    with pytest.raises(ValueError):transform(raw,stats)


def test_hash_exact_bytes(tmp_path):
    p=tmp_path/'source';p.write_bytes(b'abc')
    assert sha256(p)==hashlib.sha256(b'abc').hexdigest()


def test_validation_failure_cannot_produce_outputs(tmp_path):
    pytest.importorskip('pyarrow')
    raw,stats=sample();stats.loc[1,STATS_ID]=3
    raw.to_csv(tmp_path/'source.csv',index=False);stats.to_csv(tmp_path/'stats.csv',index=False)
    with pytest.raises(ValueError):run(tmp_path/'source.csv',tmp_path/'stats.csv',tmp_path/'out')
    assert not (tmp_path/'out'/'manifest.json').exists()


def test_end_to_end_idempotent(tmp_path):
    pytest.importorskip('pyarrow')
    raw,stats=sample();raw.to_csv(tmp_path/'source.csv',index=False);stats.to_csv(tmp_path/'stats.csv',index=False)
    first=run(tmp_path/'source.csv',tmp_path/'stats.csv',tmp_path/'out')
    second=run(tmp_path/'source.csv',tmp_path/'stats.csv',tmp_path/'out')
    assert first==second
    assert pd.read_parquet(tmp_path/'out'/'observations.parquet').shape[0]==4
