# Windows graphical acceptance — V0.8.2 (PARTIAL)

Run in extracted project directory:
```powershell
py -m pip install -e ".[dev]"
py -m pytest -q
py -m streamlit run app.py
```

## Verify manually (Windows browser)
1. Open Historian: no empty Inspector should occupy the right/left pane. Inspect Primary populates it. Close then Show Inspector from sidebar restores it; test Pin/Unpin and Make Primary.
2. Inspect mode: click a visible pH marker; if it does not update Inspector, try Box Select on marker. Record actual result and toolbar availability; **do not assume native single-click works**.
3. Open **Inspect exact observation** fallback. Pick batch, signal, elapsed time/source row and inspect. Verify exact value, elapsed time, ID and unit/provenance against source. Test invalid and missing observations omitted.
4. Open **Inspect signal summary** and verify summary/coverage match existing descriptive table. Switch tabs, inspect and test pinned persistence.
5. Toggle Zoom and Pan, use chart modebar reset/autoscale and fullscreen, switch back to Inspect. Confirm overlays, null gaps, downloaded CSV/HTML unchanged.
6. Toggle Stacked/Compact; verify readability and interactive response with 1 and 3+ selected signals.
7. Verify Analytics selector, process phases, variability small-positive IQR display, exports, unit statuses, navigation, settings, System/Light/Dark themes and layout at narrow browser widths.
8. Run complete pytest suite and report pass/fail/warnings. Do not mark PASS until browser acceptance is confirmed.

Known: Streamlit-native Plotly selection doesn't expose ordinary `plotly_click`; toolbar event success unverified locally. Browser styling and responsive behavior unverified. Four build-environment skips are due to missing DuckDB/PyArrow.
