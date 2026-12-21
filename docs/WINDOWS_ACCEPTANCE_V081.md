# V0.8.1 Windows graphical acceptance checklist

From the extracted project root in PowerShell:

```powershell
py -m pip install -e ".[dev]"
py -m compileall -q app.py src tests
py -m pytest -q
py -m streamlit run app.py
```

- [ ] Three main navigation tabs are prominent and sticky; Settings and batch selection remain accessible. Confirm full-page scrolling in light and dark themes.
- [ ] Analytics selector switches between five workspaces without lengthy scrolling; all views show their proper data.
- [ ] Relationships selector opens all three modes; Histogram, KPI correlation, Process-to-KPI inspect and downloads function.
- [ ] Batch comparison and ranking (formerly in KPIs) retain all columns, metadata and exports.
- [ ] KPI main view retains fleet charts and collapsed full-table/definitions exports.
- [ ] Analysis selector and key signal/batch selections are retained while switching workspaces and main tabs.
- [ ] Phase controls display percent boundaries; adjustments are validated. Chart shows distinct Early/Middle/Late groups. Compare exported values with V0.8 for same boundaries.
- [ ] Variability fleet median line labeled descriptive, colored teal; primary blue, inspected amber, others gray; data/CSV outputs unchanged.
- [ ] Historian source plots, exact time envelope, selected observation and HTML/CSV exports work.
- [ ] Inspector Left/Top/Right, Pin/Unpin, Close, Make Primary, auto-open work.
- [ ] Native System/Light/Dark modes, browser resize, fullscreen chart, hover, and tooltip behavior remain usable.
- [ ] Full regression has no failures; verify warnings before classifying release PASS.

Release stays PARTIAL until graphical verification.
