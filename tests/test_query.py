"""DuckDB/Parquet query contract; skipped only if dependencies absent."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from ingest import transform
from test_ingestion import sample


def test_read_only_queries_and_projection(tmp_path):
    pytest.importorskip('pyarrow');pytest.importorskip('duckdb')
    from query import get_observations,list_batches,get_batch_metadata
    raw,stats=sample(); obs,meta=transform(raw,stats)
    obs.to_parquet(tmp_path/'observations.parquet',index=False)
    meta.to_parquet(tmp_path/'batches.parquet',index=False)
    assert len(list_batches(tmp_path))==2
    assert int(get_batch_metadata(tmp_path,2).iloc[0].observation_count)==2
    selected=get_observations(tmp_path,1,['sparse'],start_hour=.3)
    assert len(selected)==1 and selected.iloc[0]['sparse']==5
    with pytest.raises(ValueError):get_observations(tmp_path,1,['missing_variable'])
