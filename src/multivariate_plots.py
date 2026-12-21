"""Pure V0.10 Plotly construction helpers; never change analytical values or identities."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.cluster.hierarchy import dendrogram


def feature_labels(features, metadata=None):
    """Presentation-only feature names; original feature keys remain in underlying data."""
    mapping = {} if metadata is None or metadata.empty else dict(zip(metadata['feature'], metadata['label']))
    return [str(mapping.get(f, f)) for f in features]


def clustering_figures(matrix: pd.DataFrame, result: dict, primary=None, inspected=None,
                       labels=None):
    """Align leaf and heatmap positions using NUMERIC axes, not mixed category axes.

    Leaf i in SciPy's dendrogram uses x=5+10*i. Transform to position i, which
    is also the heatmap's x coordinate. This avoids Plotly category/numeric axis
    collisions and empty heatmap regions at different fleet sizes.
    """
    order = result['order']
    if len(order) != len(matrix) or set(order) != set(matrix.index):
        raise ValueError('Hierarchical leaf order must contain each eligible batch exactly once')
    if not matrix.columns.equals(result['ordered'].columns):
        raise ValueError('Clustering feature columns differ from standardized feature columns')
    n = len(order)
    leaf = dendrogram(result['linkage'], no_plot=True)
    actual = result['ordered'].index[np.array(leaf['leaves'], dtype=int)].tolist()
    if actual != order:
        raise ValueError('Dendrogram and heatmap leaf order disagree')
    positions = list(range(n))
    names = [f'{int(b):03d}' + (' P' if b == primary else ' I' if b == inspected and inspected != primary else '') for b in order]
    tree = go.Figure()
    for xx, yy in zip(leaf['icoord'], leaf['dcoord']):
        tree.add_trace(go.Scatter(x=[(v - 5) / 10 for v in xx], y=yy,
                                  mode='lines', line={'color': '#0d9488', 'width': 1.6},
                                  showlegend=False, hoverinfo='skip'))
    tree.update_xaxes(range=[-.5, n-.5], tickmode='array', tickvals=positions,
                      ticktext=names, tickangle=65, title='Batches · hierarchical leaf order')
    tree.update_yaxes(title='Ward merge height (Euclidean standardized space)')
    feature_names = labels if labels is not None else list(matrix.columns)
    if len(feature_names) != len(matrix.columns):
        raise ValueError('Feature label count mismatch')
    values = matrix.loc[order].T.to_numpy(dtype=float)
    hover_data = np.empty((len(feature_names), n, 2), dtype=object)
    hover_data[:, :, 0] = np.tile(np.array(names, dtype=object), (len(feature_names), 1))
    hover_data[:, :, 1] = np.tile(np.array(feature_names, dtype=object)[:, None], (1, n))
    heat = go.Figure(go.Heatmap(z=values, x=positions, y=list(range(len(feature_names))),
                                customdata=hover_data,
                                colorscale='RdBu', reversescale=True, zmid=0,
                                colorbar={'title': 'z-score'},
                                hovertemplate='Batch %{customdata[0]}<br>Feature %{customdata[1]}<br>z = %{z:.6g}<extra></extra>'))
    heat.update_xaxes(type='linear', range=[-.5, n-.5], tickmode='array', tickvals=positions,
                      ticktext=names, tickangle=65, title='Batches · hierarchical leaf order')
    heat.update_yaxes(type='linear', range=[-.5, len(feature_names)-.5],
                      tickmode='array', tickvals=list(range(len(feature_names))), ticktext=list(feature_names),
                      title='Selected features')
    return tree, heat
