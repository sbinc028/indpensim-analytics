"""Repeatable, read-only RC1 numerical microbenchmarks (not Streamlit UI timings)."""
from __future__ import annotations
import json
import platform
import sys
from pathlib import Path
from statistics import median
from time import perf_counter
import pandas as pd
import numpy as np
import scipy
from src.ingest import transform
from src.analytics import calculate_kpis
from src.multivariate import DEFAULT_FEATURES, prepare_matrix, pca, nearest, hierarchy
from src.multivariate_plots import clustering_figures
ROOT = Path(__file__).resolve().parents[1]
def timed(func, count=3):
    trials=[]
    for _ in range(count):
        start=perf_counter();func();trials.append(perf_counter()-start)
    return {'median_seconds':round(median(trials),6),'trials_seconds':[round(v,6) for v in trials]}
def main():
    measures={}
    measures['source_csv_read']=timed(lambda:(pd.read_csv(ROOT/'data/batches.csv'),pd.read_csv(ROOT/'data/statistics.csv')))
    raw=pd.read_csv(ROOT/'data/batches.csv');stats=pd.read_csv(ROOT/'data/statistics.csv')
    measures['reconstruction']=timed(lambda:transform(raw,stats))
    obs,batches=transform(raw,stats)
    measures['kpi_calculation']=timed(lambda:calculate_kpis(obs,batches))
    kpis,_=calculate_kpis(obs,batches)
    desc=pd.DataFrame({'feature':list(DEFAULT_FEATURES)})
    measures['matrix_preparation']=timed(lambda:prepare_matrix(kpis,list(DEFAULT_FEATURES),desc))
    z=prepare_matrix(kpis,list(DEFAULT_FEATURES),desc).standardized
    measures['pca']=timed(lambda:pca(z))
    measures['all_100_nearest_queries']=timed(lambda:[nearest(z,b) for b in z.index])
    measures['ward_hierarchy']=timed(lambda:hierarchy(z))
    tree=hierarchy(z)
    measures['clustering_figures']=timed(lambda:clustering_figures(z,tree,primary=1,inspected=2))
    evidence={'platform':platform.platform(), 'python':sys.version.split()[0], 'pandas':pd.__version__, 'numpy':np.__version__, 'scipy':scipy.__version__, 'batches':len(batches), 'observations':len(obs), 'features':z.shape[1], 'repetitions':3,'scope':'in-process pure-function microbenchmarks; no Streamlit UI or cache timing', 'results':measures}
    print(json.dumps(evidence,indent=2))
if __name__=='__main__':main()
