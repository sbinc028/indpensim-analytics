# V0.6 Windows acceptance — required for PASS

Use PowerShell in the extracted `indpensim-analytics` project directory.

```powershell
py -m pip install -e ".[dev]"
py -m compileall -q app.py src tests
py -m pytest -q
py -m streamlit run app.py
```

## Manual verification checklist

- [ ] Streamlit launches; native System/Light/Dark remains available; each theme is readable.
- [ ] Historian, KPIs, Analytics are visibly distinguished and activated by a single selection; primary batch and overlays persist between tabs.
- [ ] Historian time windows, variable overlays, raw hover/selection and CSV/HTML export match V0.5.1; exact source row inspector works.
- [ ] KPI cards, up-to-four scatter grids, fleet medians, source units, coverage and full-fleet CSV remain correct.
- [ ] Analytics histogram, box plot, statistics and CSV match V0.5.1 numerical results.
- [ ] Inspector placement Left/Top/Right works; Top appears immediately above tabs and shows compact side-by-side KPI metrics.
- [ ] Closing inspector and reopening works at every placement; auto-open on/off, pin/unpin, explicit inspection and Make Primary work.
- [ ] Context is retained across tabs when enabled and cleared on changing tabs when disabled; default reset returns Right/Compact/Medium/2 decimals.
- [ ] Relationship X/Y selectors, accurate `n`, Pearson r, Spearman rho, N/A undefined cases and same-axis self-comparison work.
- [ ] Relationship markers distinguish fleet/primary/overlay/inspected by shapes; selecting a point populates inspector and a pinned inspector resists replacement.
- [ ] Pair CSV contains correct batch IDs, unrounded values, existing unit statuses and source provenance; check missing/invalid pairs are absent.
- [ ] Charts, legends, data and inspector fit typical Windows screen widths without losing essential controls.
- [ ] Test suite passes without optional-dependency skips on the intended Windows installation; investigate any failures/warnings.

**Release stays PARTIAL** until user completes these checks and reports acceptance. Browser interactions have not been verified in the Linux build environment.
