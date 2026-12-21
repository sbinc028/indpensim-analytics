# V0.9 Windows acceptance checklist — PARTIAL

From the extracted project directory (PowerShell):

```powershell
py -m pip install -e ".[dev]"
py -m pytest -q
py -m compileall -q app.py src tests
py -m streamlit run app.py
```

If required existing ingested outputs are absent, use README ingestion instructions before starting Streamlit.

Manual browser checks (System, Light and Dark):

- Three top tabs unchanged; all original five Analytics subviews work. New sixth `Multivariate Analysis` subview loads without redundant top-level tab.
- Default features are documented KPIs (no source outcomes); selectable source outcomes are labeled, units/provenance exposed. Add/remove optional signal summaries; missing/nonfinite counts and excluded features/batches are auditable.
- PCA scatter PC1/PC2 and alternate pairs, blue Primary, amber Inspected, neutral others; hover coordinates; explained variance, signed loadings and magnitude chart. Try point selection, then explicit fallback Inspect. Check pinned Inspector is respected and Make Primary retains behavior.
- Similarity nearest-neighbor ordering/distances and signed difference heatmap; change reference, number of neighbors, and inspect selection.
- Clustering dendrogram ordering agrees with heatmap; cut to 2/3/etc groups and export assignments. No quality labels.
- Batch Profiles primary-versus-alternatives, exact original values; Data Quality finite/missing heatmap; check CSV exports and source units.
- Test with one feature, one constant feature (if available), missing values, few effective batches, and a Primary batch excluded from cohort. No crash/misleading chart.
- Check Historian observation interactions, KPIs, all five pre-existing Analytics views, native theme, Inspector placement (Left/Top/Right), Pin/Unpin, Close/Show, download links, browser responsiveness.

**Release acceptance** requires user-local graphical confirmation plus full dependency-backed regression. Automated tests in the build environment do not replace this.
