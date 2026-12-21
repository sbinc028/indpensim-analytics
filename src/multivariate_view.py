"""V0.9 visual-first Streamlit workspace; all calculations delegated to multivariate.py."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.multivariate_plots import clustering_figures, feature_labels
from src.analytics import METRICS
from src.kpi_display import kpi_unit
from src.multivariate import (DEFAULT_FEATURES, SIGNAL_METHODS, signal_features, prepare_matrix,
                              pca, nearest, feature_differences, hierarchy, clusters, correlations)

BLUE, AMBER, GRAY, TEAL = '#2563eb', '#d97706', '#94a3b8', '#0d9488'


def color(bid, primary, inspected):
    return BLUE if bid == primary else AMBER if bid == inspected else GRAY


def desc_table(metadata, chosen_signals):
    records = []
    for key, (name, col, kind) in METRICS.items():
        matching = metadata.loc[metadata.source_column == col]
        status = str(matching.iloc[0].verification_status) if len(matching) else 'DERIVED'
        unit = kpi_unit(key, metadata)
        records.append({'feature': key, 'label': name, 'source_table': 'statistics' if kind == 'source' else 'observations',
                        'source_column': col, 'definition': kind, 'feature_type': 'Source-reported outcome' if kind == 'source' else 'Calculated KPI',
                        'unit': unit, 'unit_status': status})
    for col, method in chosen_signals:
        info = metadata.loc[metadata.source_column == col]
        row = info.iloc[0] if len(info) else None
        records.append({'feature': f'signal::{col}::{method}',
                        'label': f'{str(row.display_name) if row is not None else col} · {method}',
                        'source_table': 'observations', 'source_column': col,
                        'definition': f'unweighted sample {method} (ddof=1 for std)',
                        'feature_type': 'Signal summary',
                        'unit': str(row.unit_header_unverified) if row is not None else 'Unverified',
                        'unit_status': str(row.verification_status) if row is not None else 'UNVERIFIED'})
    return pd.DataFrame(records)


def frame(fig, height=320):
    fig.update_layout(height=height, margin=dict(l=42, r=22, t=32, b=48),
                      legend=dict(orientation='h', y=1.12), hovermode='closest')
    return fig


def scatter_pc(result, x, y, primary, inspected):
    scores = result['scores']
    ratios = result['explained_variance']
    fig = go.Figure()
    for label, bidlist, clr, size in (
        ('Other', [b for b in scores.index if b != primary and b != inspected], GRAY, 9),
        ('Primary', [primary] if primary in scores.index else [], BLUE, 16),
        ('Inspected', [inspected] if inspected in scores.index and inspected != primary else [], AMBER, 16)):
        if not bidlist:
            continue
        xy = scores.loc[bidlist]
        fig.add_trace(go.Scatter(x=xy[x], y=xy[y], mode='markers', name=label,
                                 marker={'color': clr, 'size': size, 'line': {'width': 1, 'color': 'white'}},
                                 customdata=np.array(bidlist).reshape(-1, 1),
                                 text=[f'Batch {int(b):03d}' for b in bidlist],
                                 hovertemplate='%{text}<br>'+x+': %{x:.6g}<br>'+y+': %{y:.6g}<extra></extra>'))
    fig.update_xaxes(title=f'{x} · {ratios[x]:.1%} explained')
    fig.update_yaxes(title=f'{y} · {ratios[y]:.1%} explained')
    return frame(fig)


def render(kpis, metadata, primary, inspected, ids, get_signal_observations, set_inspection):
    """Render the new Analytics subview without changing legacy analysis states."""
    st.subheader('Multivariate Analysis')
    st.caption('Exploratory batch relationships · standardized measurements · not quality or causal inference')
    default = [key for key in DEFAULT_FEATURES if key in METRICS]
    opts = list(METRICS)
    if 'v09_features' not in st.session_state:
        st.session_state.v09_features = default
    chosen_kpis = st.multiselect('Batch KPI features', opts, key='v09_features',
                                 format_func=lambda k: f'{METRICS[k][0]} · {kpi_unit(k, metadata)}')
    with st.expander('Optional signal summaries (original observations)'):
        allowed = ['Penicillin concentration(P:g/L)', 'Vessel Volume(V:L)',
                   'pH(pH:pH)', 'Temperature(T:K)',
                   'Dissolved oxygen concentration(DO2:mg/L)']
        allowed = [x for x in allowed if x in metadata.source_column.values]
        chosen_columns = st.multiselect('Observation signals', allowed, key='v09_summary_signals',
                                        format_func=lambda x: str(metadata.loc[metadata.source_column == x, 'display_name'].iloc[0]))
        chosen_methods = st.multiselect('Summary functions', SIGNAL_METHODS, default=['mean'],
                                        key='v09_summary_methods')
        st.caption('Observed values only; no resampling, interpolation, or time weighting. Sample SD uses ddof=1.')
    combinations = [(column, method) for column in chosen_columns for method in chosen_methods]
    summary = None
    if combinations:
        obs = get_signal_observations(tuple(chosen_columns))
        summary = signal_features(obs, chosen_columns, chosen_methods)
    descriptions = desc_table(metadata, combinations)
    selected = chosen_kpis + [f'signal::{c}::{m}' for c, m in combinations]
    if not selected:
        st.info('Select at least one feature.')
        return
    try:
        matrix = prepare_matrix(kpis, selected, descriptions, summary)
    except ValueError as exc:
        st.warning(str(exc))
        return
    standardized = matrix.standardized
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Eligible batches', len(standardized))
    c2.metric('Excluded batches', len(matrix.raw) - len(standardized))
    c3.metric('Effective features', standardized.shape[1])
    c4.metric('Excluded features', len(matrix.excluded_features))
    with st.expander('Feature provenance, scaling and exclusions'):
        st.dataframe(matrix.metadata, hide_index=True, use_container_width=True)
        st.dataframe(matrix.parameters, hide_index=True, use_container_width=True)
        if not matrix.excluded_batches.empty:
            st.dataframe(matrix.excluded_batches, hide_index=True, use_container_width=True)
        high = correlations(standardized)
        if not high.empty:
            st.warning(f'{len(high)} highly correlated feature pair(s) (|Pearson r| ≥ 0.95); retained by design.')
            st.dataframe(high, hide_index=True)
        st.caption('Z = (value − complete-cohort mean) / population SD (ddof=0). Missing values: complete case; no imputation.')
    if len(standardized) < 2 or standardized.shape[1] < 1:
        st.warning('At least two eligible batches and one variable feature are required for the visual analyses.')
        _quality(matrix, primary, inspected)
        return
    view = st.segmented_control('Multivariate view',
                                ['PCA', 'Similarity', 'Clustering', 'Batch Profiles', 'Data Quality'],
                                default='PCA', key='v09_mv_view', width='stretch') or 'PCA'
    if view == 'PCA':
        _pca(standardized, matrix, primary, inspected, set_inspection)
    elif view == 'Similarity':
        _similarity(standardized, matrix, primary, inspected, set_inspection)
    elif view == 'Clustering':
        _cluster(standardized, matrix, primary, inspected, set_inspection)
    elif view == 'Batch Profiles':
        _profiles(standardized, matrix, primary, inspected, set_inspection)
    else:
        _quality(matrix, primary, inspected)


def _pca(standardized, matrix, primary, inspected, set_inspection):
    result = pca(standardized)
    scores, loadings, ratios = result['scores'], result['loadings'], result['explained_variance']
    st.caption('Nearby points have similar standardized feature patterns. PCA summarizes variation; it does not indicate batch quality.')
    st.caption(f'SVD PCA · {result["rank"]} nonzero component(s) · axis signs fixed by dominant loading')
    if len(ratios) >= 2:
        st.caption(f'PC1: {ratios.iloc[0]:.1%} · PC2: {ratios.iloc[1]:.1%} · combined: {ratios.iloc[:2].sum():.1%} of variation')
    if len(scores.columns) >= 2:
        x, y = st.columns(2)
        cx = x.selectbox('Horizontal component', scores.columns, index=0, key='v09_pc_x')
        cy = y.selectbox('Vertical component', scores.columns, index=1, key='v09_pc_y')
        fig = scatter_pc(result, cx, cy, primary, inspected)
        event = st.plotly_chart(fig, use_container_width=True, on_select='rerun', key='v09_pca_plot',
                                selection_mode=('points',))
        pts = event.selection.points if event and event.selection else []
        if pts:
            custom = pts[0].get('customdata')
            if custom is not None:
                bid = int(custom[0] if isinstance(custom, (list, tuple)) else custom)
                set_inspection('batch', batch_id=bid)
    else:
        st.info('Only one principal component is available; PC1/PC2 scatter is not defined.')
        st.bar_chart(scores)
    a, b = st.columns(2)
    with a:
        fig = go.Figure(go.Bar(x=ratios.index, y=ratios.values, name='Component', marker_color=TEAL,
                               hovertemplate='%{x}: %{y:.2%}<extra></extra>'))
        fig.add_trace(go.Scatter(x=ratios.index, y=ratios.cumsum(), name='Cumulative',
                                 mode='lines+markers', yaxis='y2'))
        fig.update_layout(yaxis={'tickformat': '.0%', 'title': 'Per-component variance'},
                          yaxis2={'overlaying': 'y', 'side': 'right', 'range': [0, 1.05], 'tickformat': '.0%'})
        st.plotly_chart(frame(fig, 300), use_container_width=True)
    with b:
        pick = st.selectbox('Loadings for component', scores.columns, key='v09_loading_pc')
        values = loadings[pick].sort_values()
        display = dict(zip(loadings.index, feature_labels(loadings.index, matrix.metadata)))
        fig = go.Figure(go.Bar(x=values.values, y=[display[v] for v in values.index], orientation='h', marker_color=TEAL,
                               hovertemplate='%{y}: %{x:.6g}<extra></extra>'))
        fig.update_xaxes(title='Orthonormal component coefficient (signed)')
        st.plotly_chart(frame(fig, 300), use_container_width=True)
    mag = loadings.abs().pow(2).div(loadings.pow(2).sum(axis=0), axis=1) * 100
    st.plotly_chart(frame(go.Figure(go.Heatmap(z=mag.values, x=mag.columns, y=mag.index,
                                              colorscale='Teal', hovertemplate='%{y}, %{x}: %{z:.2f}%<extra></extra>')), 270),
                    use_container_width=True)
    st.caption('Squared coefficient contribution (% within each component); not explained variance or causal importance.')
    eligible_ids = scores.index.tolist()
    focus = st.selectbox('Inspect PCA batch', eligible_ids,
                         index=eligible_ids.index(inspected if inspected in eligible_ids else primary if primary in eligible_ids else eligible_ids[0]),
                         format_func=lambda i: f'Batch {int(i):03d}', key='v09_pca_inspect')
    st.caption('Coordinates: ' + ' · '.join(f'{k} {v:.5g}' for k, v in scores.loc[focus].items()))
    if st.button('Inspect selected batch', key='v09_pca_inspect_button'):
        set_inspection('batch', explicit=True, batch_id=int(focus))
        st.rerun()
    with st.expander('Full PCA coordinates, coefficients and variance'):
        st.dataframe(scores, use_container_width=True)
        st.dataframe(loadings, use_container_width=True)
        st.dataframe(pd.DataFrame({'explained_fraction': ratios, 'eigenvalue': result['eigenvalues']}))
    st.download_button('PCA scores CSV', scores.to_csv(index_label='canonical_batch_id'), 'indpensim-v09-pca-scores.csv')
    st.download_button('PCA loadings CSV', loadings.to_csv(index_label='feature'), 'indpensim-v09-pca-loadings.csv')


def _similarity(z, matrix, primary, inspected, set_inspection):
    st.caption('Smaller Euclidean distances indicate more similar batch profiles across all selected standardized features.')
    candidates = z.index.tolist()
    default = inspected if inspected in candidates else primary if primary in candidates else candidates[0]
    reference = st.selectbox('Reference batch', candidates, index=candidates.index(default),
                             format_func=lambda b: f'Batch {int(b):03d}', key='v09_reference')
    neighbors = nearest(z, reference)
    if neighbors.empty:
        st.info('No other eligible batches.')
        return
    count = st.slider('Closest neighbors', 1, len(neighbors), min(10, len(neighbors)), key='v09_neighbor_count')
    closest = neighbors.head(count)
    colors = [color(b, primary, inspected) for b in closest.canonical_batch_id]
    fig = go.Figure(go.Bar(y=[f'Batch {int(b):03d}' for b in closest.canonical_batch_id],
                           x=closest.distance, orientation='h', marker_color=colors,
                           text=[f'{d:.3g}' for d in closest.distance], textposition='outside', cliponaxis=False,
                           customdata=closest.canonical_batch_id,
                           hovertemplate='%{y}<br>Euclidean z-distance %{x:.8g}<extra></extra>'))
    fig.update_yaxes(autorange='reversed')
    fig.update_xaxes(title='Euclidean distance in complete standardized feature space')
    st.plotly_chart(frame(fig, max(270, 27 * len(closest) + 95)), use_container_width=True)
    pick = st.multiselect('Neighbors for difference heatmap', closest.canonical_batch_id.tolist(),
                          default=closest.canonical_batch_id.head(min(5, len(closest))).tolist(),
                          format_func=lambda b: f'Batch {int(b):03d}', key='v09_similarity_compare')
    if pick:
        diff = feature_differences(z, reference, pick)
        fig = go.Figure(go.Heatmap(z=diff.values, x=feature_labels(diff.columns, matrix.metadata),
                                   y=[f'Batch {int(b):03d}' for b in diff.index],
                                   colorscale='RdBu', reversescale=True, zmid=0,
                                   colorbar={'title': 'Δ z'},
                                   hovertemplate='%{y} − reference, %{x}: %{z:.6g}<extra></extra>'))
        st.plotly_chart(frame(fig, max(270, 30 * len(diff) + 110)), use_container_width=True)
        st.caption('Signed difference = neighbor z-score − reference z-score. Full feature space; no quality interpretation.')
        selected = st.selectbox('Inspect neighbor', pick, format_func=lambda b: f'Batch {int(b):03d}',
                                key='v09_neighbor_inspect')
        st.write('Distance:', f'{float(neighbors.set_index("canonical_batch_id").loc[selected, "distance"]):.8g}')
        with st.expander('Feature-level values and provenance'):
            table = pd.DataFrame({'reference_original': matrix.raw.loc[reference],
                                  'neighbor_original': matrix.raw.loc[selected],
                                  'neighbor_minus_reference_z': (z.loc[selected] - z.loc[reference])})
            st.dataframe(table, use_container_width=True)
        if st.button('Inspect neighbor batch', key='v09_neighbor_inspect_button'):
            set_inspection('batch', explicit=True, batch_id=int(selected))
            st.rerun()
    st.download_button('All neighbor distances CSV', neighbors.to_csv(index=False), 'indpensim-v09-neighbors.csv')


def _cluster(z, matrix, primary, inspected, set_inspection):
    result = hierarchy(z)
    ordered = result['order']
    n = len(z)
    num = st.slider('Exploratory groups (flat cut)', 1, n, min(3, n), key='v09_group_count')
    membership = clusters(result, num)
    dend_fig, heat_fig = clustering_figures(z, result, primary, inspected,
                                            feature_labels(z.columns, matrix.metadata))
    st.caption('Branches group batches by their standardized feature patterns; groups are exploratory, not quality classes.')
    st.plotly_chart(frame(dend_fig, 420), use_container_width=True)
    st.plotly_chart(frame(heat_fig, max(300, 28 * len(z.columns) + 130)), use_container_width=True)
    counts = membership.groupby('exploratory_cluster').size()
    st.caption('Group sizes: ' + ' · '.join(f'{int(g)}: {int(v)} batches' for g, v in counts.items()))
    st.caption('Primary: ' + (f'{primary:03d}' if primary in z.index else 'ineligible') + ' · Inspected: '
               + (f'{inspected:03d}' if inspected in z.index else 'none/ineligible'))
    st.caption('Ward linkage + Euclidean distances. Flat groups are exploratory cuts, not validated process categories.')
    st.dataframe(membership.sort_values(['exploratory_cluster', 'canonical_batch_id']), hide_index=True)
    st.download_button('Cluster assignments CSV', membership.to_csv(index=False), 'indpensim-v09-clusters.csv')
    selected = st.selectbox('Inspect cluster batch', ordered, format_func=lambda b: f'Batch {int(b):03d}', key='v09_cluster_inspect')
    if st.button('Inspect batch', key='v09_cluster_inspect_btn'):
        set_inspection('batch', explicit=True, batch_id=int(selected))
        st.rerun()


def _profiles(z, matrix, primary, inspected, set_inspection):
    st.caption('Zero is the selected complete cohort mean; positive and negative values are standardized differences.')
    valid = z.index.tolist()
    if primary not in valid:
        st.warning('Primary batch is incomplete for current selected features; choose another primary batch.')
        return
    optional = [i for i in valid if i != primary]
    defaults = [inspected] if inspected in optional else optional[:1]
    compare = st.multiselect('Alternative batches (up to 4)', optional, default=defaults,
                             max_selections=4, key='v09_profile_compare',
                             format_func=lambda b: f'Batch {int(b):03d}')
    chosen = [primary, *compare]
    fig = go.Figure()
    display_names = feature_labels(z.columns, matrix.metadata)
    for bid in chosen:
        vals = z.loc[bid]
        fig.add_trace(go.Scatter(x=display_names, y=vals.values, mode='lines+markers',
                                 name=f'Batch {int(bid):03d}' + (' · Primary' if bid == primary else ''),
                                 line={'color': color(bid, primary, inspected), 'width': 3 if bid == primary else 2},
                                 customdata=matrix.raw.loc[bid, vals.index].to_numpy().reshape(-1, 1),
                                 hovertemplate='%{x}<br>z-score %{y:.5g}<br>Original value %{customdata[0]:.9g}<extra></extra>'))
    fig.update_yaxes(title='Standardized feature value (z-score)', zeroline=True)
    fig.update_xaxes(title='Feature (fixed selected order)', tickangle=35)
    st.plotly_chart(frame(fig, 350), use_container_width=True)
    with st.expander('Exact original values and standardized differences'):
        st.dataframe(matrix.raw.loc[chosen].T, use_container_width=True)
        if compare:
            st.dataframe(z.loc[compare].subtract(z.loc[primary]).T, use_container_width=True)
    st.download_button('Profile values CSV', matrix.raw.loc[chosen].to_csv(index_label='canonical_batch_id'),
                       'indpensim-v09-profiles.csv')


def _quality(matrix, primary, inspected):
    st.caption('Coverage shows which batches contain finite feature values; missing values are not automatically imputed.')
    complete = bool(matrix.coverage.to_numpy().all())
    if complete:
        st.success(f'Complete coverage: {len(matrix.coverage)} batches × {len(matrix.coverage.columns)} selected features.')
    labels = [f'{int(i):03d}' + (' P' if i == primary else ' I' if i == inspected else '')
              for i in matrix.coverage.index]
    if not complete:
        fig = go.Figure(go.Heatmap(z=matrix.coverage.T.astype(int).values,
                                   x=labels, y=feature_labels(matrix.coverage.columns, matrix.metadata),
                                   colorscale=[[0, '#e5e7eb'], [1, TEAL]], zmin=0, zmax=1,
                                   colorbar={'tickvals': [0, 1], 'ticktext': ['Missing', 'Finite']},
                                   hovertemplate='Batch %{x}<br>Feature %{y}<br>Finite=%{z}<extra></extra>'))
        st.plotly_chart(frame(fig, max(330, 28 * len(matrix.coverage.columns) + 100)), use_container_width=True)
    st.caption('P = Primary · I = Inspected. Effective feature exclusions and complete-case batch exclusions are separate.')
    feature_stats = pd.DataFrame({'feature': matrix.coverage.columns,
                                  'finite_batches': matrix.coverage.sum().to_numpy(),
                                  'missing_batches': (~matrix.coverage).sum().to_numpy(),
                                  'used_in_model': matrix.coverage.columns.isin(matrix.standardized.columns)})
    with st.expander('Complete feature and batch eligibility'):
        st.dataframe(matrix.coverage.astype(int).T, use_container_width=True)
        st.dataframe(feature_stats, hide_index=True)
        st.dataframe(matrix.excluded_features, hide_index=True)
        st.dataframe(matrix.excluded_batches, hide_index=True)
    st.download_button('Feature coverage CSV', matrix.coverage.astype(int).to_csv(index_label='canonical_batch_id'),
                       'indpensim-v09-feature-coverage.csv')
    st.download_button('Feature metadata CSV', matrix.metadata.to_csv(index=False), 'indpensim-v09-feature-metadata.csv')
