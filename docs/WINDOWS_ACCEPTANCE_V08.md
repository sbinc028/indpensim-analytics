# V0.8 Windows acceptance checklist — NOT YET EXECUTED

PowerShell from unzipped `indpensim-analytics`:

```powershell
py -m pip install -e ".[dev]"
py -m compileall -q app.py src tests
py -m pytest -q
py -m streamlit run app.py
```

## Verify in Streamlit
- [ ] Tabs Historian / KPIs / Analytics: larger icons/labels, clickable, active state, sticky during scrolling; app heading scrolls away.
- [ ] Settings always accessible; Primary batch / previous / next and overlays persist across tabs.
- [ ] Historian-only signal controls do not appear in KPIs/Analytics; overlay expander retains values.
- [ ] Inspector Left/Top/Right, Pin/Unpin, Close/Open, Make Primary, point inspection and fleet comparisons still work.
- [ ] Light, Dark, System native Streamlit theme and readable chart axes, legends, inspector, and settings.
- [ ] Historian original signals/overlays, CSV and HTML export unchanged.
- [ ] Envelope: choose process signal, optional both bands, changing batch contributions across time, Primary excluded from reference; export full precision; no invented bridging of missing Primary observations.
- [ ] Phases: default one-third/two-thirds, adjustable boundaries, sparse signals, empty phases, counts, provenance, selected batch chart, fleet CSV.
- [ ] Variability: sample SD, CV undefined for zero mean, fleet median/IQR, count coverage, full precision exports.
- [ ] Existing KPI cards, ranking, comparison, process–KPI and KPI–KPI relationships and exports still function.
- [ ] Browser layout under narrow/wide windows; Plotly chart selection & fallback inspection.

**Release remains PARTIAL** until user confirms Windows dependency-backed regression and graphical checks. No browser or Streamlit runtime execution was possible in build environment.
