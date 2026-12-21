# V0.10 — Windows acceptance checklist (PARTIAL)

From the extracted `indpensim-analytics` directory, run:

```powershell
py -m pip install -e ".[dev]"
py -m pytest -q
py -m compileall -q app.py src tests
py -m streamlit run app.py
```

Manual verification (not performed by build environment):

- [ ] All three top-level tabs and all six Analytics subviews load, retain selections, and avoid stale views.
- [ ] Clustering: 100 eligible batches and smaller subsets render a complete heatmap from first to last batch, not a far-right sliver or an empty region.
- [ ] Dendrogram and heatmap display identical left-to-right leaf order; confirm primary `P`, inspected `I`, feature labels, signed standardized z-values, and cluster size counts.
- [ ] PCA scatter, loadings, explained variance and CSVs; similarity bars/heatmap, profiles and coverage; source-backed Inspector actions.
- [ ] Historian raw-valued traces and null gaps, overlays, inspection, elapsed-window filter, and CSV/HTML exports.
- [ ] KPI original calculated values, comparisons, ranks, distributions, and exports unchanged.
- [ ] Inspector pin/unpin, close/reopen, primary promotion, Left/Top/Right, and Settings behavior.
- [ ] Native System/Light/Dark modes readable, without custom theme override; browser resize and long feature names.
- [ ] No chart-generated `trace 0` legends, clipping, or undesired blank plot regions in exercised charts.
- [ ] Compare exact source CSV, Parquet and manifest checksums with supplied V0.9 baseline.

**Status stays PARTIAL** until local graphical and complete dependency-backed Windows checks pass. No scientific validation or biological quality claims are implied.
