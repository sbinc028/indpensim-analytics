# V0.8.3 Windows acceptance — PARTIAL

Run from extracted `indpensim-analytics` folder in PowerShell:

```powershell
py -m pip install -e ".[dev]"
py -m pytest -q
py -m streamlit run app.py
```

Check all in native System, Light, Dark modes:

- [ ] Historian Inspect box selects horizontal **elapsed-time** interval; compare to reliable slider fallback; vertical box limits do not change statistics.
- [ ] Moving/resizing/clearing chart selection does not leave stale Inspector. If browser does not emit new bounds, document behavior and use fallback.
- [ ] Sparse/null/duplicate-time test: valid count, count coverage, selection vs observed boundaries, sample SD, no interpolation.
- [ ] Full-batch comparison, source provenance, unit verification, CSV and HTML downloads.
- [ ] Inspector automatic contextual changes; pin/unpin, Close/Show, Left/Top/Right, Make Primary.
- [ ] Four KPI charts synchronize inspected batch, do not dim others, and clear inspection; missing values remain missing.
- [ ] KPI Inspector difference = Inspected − Primary, safe percentage denominator, correct fleet median and counts.
- [ ] Comparison essential/detail tables and CSV; ranking chart ascending/descending and full table/CSV.
- [ ] Phase fills and role markings, boundary sliders, full-precision CSV.
- [ ] Variability scatter/distribution and exports; five Analytics views and three top-level tabs remain.
- [ ] No new errors on switching tabs, changing batches/signals, toggling theme, or exporting.

Mark PASS only after these local browser checks and complete Windows regression suite.
