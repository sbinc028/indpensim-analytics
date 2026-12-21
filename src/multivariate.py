"""V0.9 exploratory batch-level multivariate methods; pure, source-preserving calculations."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, leaves_list, fcluster
from scipy.spatial.distance import pdist

from src.analytics import METRICS

# Excludes source-reported outcomes and low-information identifiers by default.
DEFAULT_FEATURES = ('duration_hours', 'peak_penicillin', 'final_volume',
                    'mean_ph', 'mean_temperature', 'peak_biomass')
SIGNAL_METHODS = ('mean', 'min', 'max', 'std')


@dataclass
class Matrix:
    raw: pd.DataFrame                 # all batches; includes incomplete rows
    standardized: pd.DataFrame        # complete cases, variable columns only
    metadata: pd.DataFrame            # selected feature descriptions and statuses
    coverage: pd.DataFrame            # booleans for original finite measurements
    excluded_batches: pd.DataFrame
    excluded_features: pd.DataFrame
    parameters: pd.DataFrame


def signal_features(observations: pd.DataFrame, columns: list[str], methods: list[str]) -> pd.DataFrame:
    """Observed-value unweighted summaries, independently grouped by canonical batch ID."""
    if not columns or not methods:
        return pd.DataFrame(columns=['canonical_batch_id'])
    if set(methods) - set(SIGNAL_METHODS) or set(columns) - set(observations):
        raise ValueError('Unsupported signal summary')
    if observations.canonical_batch_id.isna().any():
        raise ValueError('Missing batch identity')
    rows = []
    for col in columns:
        vals = pd.to_numeric(observations[col], errors='coerce').replace([np.inf, -np.inf], np.nan)
        grouped = vals.groupby(observations.canonical_batch_id, sort=True)
        for method in methods:
            rows.append(grouped.agg(method).rename(f'signal::{col}::{method}'))
    result = pd.concat(rows, axis=1) if rows else pd.DataFrame()
    result.index.name = 'canonical_batch_id'
    return result.reset_index()


def prepare_matrix(kpis: pd.DataFrame, chosen: list[str], descriptions: pd.DataFrame,
                   summaries: pd.DataFrame | None = None) -> Matrix:
    """Complete-case, population SD (ddof=0) z-scores on full eligible cohort.

    Variance checks are performed after complete-case filtering, and repeated if
    excluding constants changes cohort eligibility (it cannot with complete cases).
    """
    if not chosen or len(set(chosen)) != len(chosen):
        raise ValueError('Select distinct numeric features')
    if kpis.canonical_batch_id.isna().any() or kpis.canonical_batch_id.duplicated().any():
        raise ValueError('Missing/duplicate batch identities')
    source = kpis.copy()
    if summaries is not None and len(summaries.columns) > 1:
        if summaries.canonical_batch_id.isna().any() or summaries.canonical_batch_id.duplicated().any():
            raise ValueError('Invalid signal summary identities')
        source = source.merge(summaries, on='canonical_batch_id', how='left', validate='one_to_one', sort=False)
    if set(chosen) - set(source):
        raise ValueError('Unknown features')
    if set(chosen) - set(descriptions.feature):
        raise ValueError('Feature provenance missing')
    if any(c == 'canonical_batch_id' or c.lower().endswith('row_id') for c in chosen):
        raise ValueError('Identifiers cannot be included')
    source = source.sort_values('canonical_batch_id', kind='stable').set_index('canonical_batch_id')
    raw = source[chosen].apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan)
    coverage = raw.notna()
    # Zero-variance or all-missing features need not exclude otherwise valid batches.
    keep = []
    excluded = []
    for feature in chosen:
        finite = raw[feature].dropna()
        if finite.empty:
            excluded.append((feature, 'No finite observations'))
        elif finite.nunique() < 2:
            excluded.append((feature, 'Constant across available batches'))
        else:
            keep.append(feature)
    complete = raw[keep].dropna() if keep else raw.iloc[:0, :0]
    # Variance can become zero on the common cohort; remove and recompute eligibility.
    while keep and len(complete):
        constant = [col for col in keep if complete[col].nunique() < 2]
        if not constant:
            break
        excluded.extend((col, 'Constant on complete-case cohort') for col in constant)
        keep = [col for col in keep if col not in constant]
        complete = raw[keep].dropna() if keep else raw.iloc[:0, :0]
    means = complete.mean(axis=0)
    scales = complete.std(axis=0, ddof=0)
    standardized = (complete - means) / scales if keep and len(complete) else complete.copy()
    noneligible = raw.index.difference(standardized.index)
    missing = raw.loc[noneligible, keep].isna().sum(axis=1) if keep else pd.Series(0, index=noneligible)
    excluded_batches = pd.DataFrame({'canonical_batch_id': noneligible,
                                     'missing_selected_features': missing.to_numpy()})
    desc = descriptions.set_index('feature').loc[chosen].reset_index()
    desc['included'] = desc.feature.isin(keep)
    reasons = dict(excluded)
    desc['exclusion_reason'] = desc.feature.map(reasons).fillna('')
    parameters = pd.DataFrame({'feature': keep, 'mean': means.reindex(keep).to_numpy(),
                               'population_sd_ddof0': scales.reindex(keep).to_numpy(),
                               'eligible_n': len(complete)})
    return Matrix(raw, standardized, desc, coverage, excluded_batches,
                  pd.DataFrame(excluded, columns=['feature', 'reason']), parameters)


def pca(matrix: pd.DataFrame) -> dict:
    """SVD PCA; orthonormal feature axes; deterministic largest-loading sign convention."""
    x = matrix.to_numpy(dtype=float)
    n, p = x.shape
    if n < 2 or p < 1 or not np.isfinite(x).all():
        raise ValueError('PCA requires >=2 complete batches, >=1 feature and finite data')
    # Stabilize the numerical rank and use no solver randomness.
    u, singular, vt = np.linalg.svd(x, full_matrices=False)
    rank = int(np.linalg.matrix_rank(x))
    k = min(n - 1, p)
    scores = u[:, :k] * singular[:k]
    components = vt[:k].copy()
    for j in range(k):
        pivot = int(np.argmax(np.abs(components[j])))
        if components[j, pivot] < 0:
            components[j] *= -1
            scores[:, j] *= -1
    eigen = singular[:k] ** 2 / (n - 1)
    total = float(np.sum(singular ** 2))
    ratios = singular[:k] ** 2 / total if total > 0 else np.zeros(k)
    names = [f'PC{i+1}' for i in range(k)]
    return {'scores': pd.DataFrame(scores, index=matrix.index, columns=names),
            'loadings': pd.DataFrame(components.T, index=matrix.columns, columns=names),
            'explained_variance': pd.Series(ratios, index=names),
            'eigenvalues': pd.Series(eigen, index=names), 'rank': rank}


def nearest(matrix: pd.DataFrame, reference: int) -> pd.DataFrame:
    if reference not in matrix.index:
        raise ValueError('Reference batch is not eligible')
    delta = matrix.subtract(matrix.loc[reference], axis='columns')
    dist = np.sqrt((delta ** 2).sum(axis=1))
    result = pd.DataFrame({'canonical_batch_id': matrix.index, 'distance': dist.to_numpy()})
    result = result[result.canonical_batch_id != reference]
    return result.sort_values(['distance', 'canonical_batch_id'], kind='stable').reset_index(drop=True)


def feature_differences(matrix: pd.DataFrame, reference: int, others: list[int]) -> pd.DataFrame:
    if reference not in matrix.index or set(others) - set(matrix.index):
        raise ValueError('Ineligible batch')
    if len(others) != len(set(others)):
        raise ValueError('Duplicate comparison batches')
    return matrix.loc[others].subtract(matrix.loc[reference], axis='columns')


def hierarchy(matrix: pd.DataFrame) -> dict:
    if len(matrix) < 2 or matrix.shape[1] < 1 or not np.isfinite(matrix.to_numpy()).all():
        raise ValueError('Clustering requires >=2 finite batches and >=1 feature')
    ordered = matrix.sort_index(kind='stable')
    distances = pdist(ordered.to_numpy(), metric='euclidean')
    tree = linkage(distances, method='ward', optimal_ordering=True)
    order = ordered.index[leaves_list(tree)].tolist()
    return {'linkage': tree, 'order': order, 'ordered': ordered}


def clusters(result: dict, groups: int) -> pd.DataFrame:
    n = len(result['ordered'])
    if not 1 <= groups <= n:
        raise ValueError('Invalid cluster count')
    # cut_tree honors exact cluster count; fcluster(maxclust) need not.
    from scipy.cluster.hierarchy import cut_tree
    labels = cut_tree(result['linkage'], n_clusters=groups).ravel() + 1
    return pd.DataFrame({'canonical_batch_id': result['ordered'].index,
                         'exploratory_cluster': labels})


def correlations(matrix: pd.DataFrame, threshold: float = .95) -> pd.DataFrame:
    if len(matrix) < 2 or matrix.shape[1] < 2:
        return pd.DataFrame(columns=['feature_a', 'feature_b', 'pearson_r'])
    corr = matrix.corr()
    return pd.DataFrame([{'feature_a': a, 'feature_b': b, 'pearson_r': corr.loc[a, b]}
                         for i, a in enumerate(matrix.columns) for b in matrix.columns[i+1:]
                         if abs(corr.loc[a, b]) >= threshold])
