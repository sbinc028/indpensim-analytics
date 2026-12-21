"""V0.10 plot geometry and label regression without Streamlit runtime."""
import numpy as np
import pandas as pd
import pytest

from src.multivariate import hierarchy
from src.multivariate_plots import clustering_figures, feature_labels


@pytest.mark.parametrize('n,p', [(2, 1), (7, 3), (100, 9)])
def test_complete_heatmap_and_dendrogram_share_order(n, p):
    rng = np.random.default_rng(39)
    ids = np.arange(101, 101+n)
    z = pd.DataFrame(rng.normal(size=(n, p)), index=ids,
                     columns=[f'feature_{i}' for i in range(p)])
    result = hierarchy(z)
    labels = [f'Readable {i}' for i in range(p)]
    tree, heat = clustering_figures(z, result, ids[0], ids[-1], labels)
    assert np.asarray(heat.data[0].z).shape == (p, n)
    np.testing.assert_array_equal(heat.data[0].z, z.loc[result['order']].T)
    assert list(heat.data[0].x) == list(range(n))
    assert list(heat.layout.xaxis.ticktext) == list(tree.layout.xaxis.ticktext)
    assert list(heat.layout.yaxis.ticktext) == labels
    assert heat.layout.xaxis.range == tree.layout.xaxis.range
    assert 'P' in heat.layout.xaxis.ticktext[result['order'].index(ids[0])]
    assert 'I' in heat.layout.xaxis.ticktext[result['order'].index(ids[-1])]
    assert all(trace.showlegend is False for trace in tree.data)
    assert all(min(trace.x) >= -0.5 and max(trace.x) <= n-0.5 for trace in tree.data)


def test_invalid_leaf_order_and_label_count():
    z = pd.DataFrame({'a': [1., 2., 3.]}, index=[1, 2, 3])
    result = hierarchy(z)
    with pytest.raises(ValueError):
        clustering_figures(z, result, labels=['a', 'b'])
    bad = dict(result, order=[1, 1, 3])
    with pytest.raises(ValueError):
        clustering_figures(z, bad)


def test_display_labels_preserve_keys():
    cols = ['original_key', 'unknown']
    metadata = pd.DataFrame({'feature': ['original_key'], 'label': ['Readable name']})
    assert feature_labels(cols, metadata) == ['Readable name', 'unknown']
    assert cols == ['original_key', 'unknown']
