# V0.7 Windows acceptance checklist — PARTIAL until verified

Open PowerShell from extracted project folder:

```powershell
py -m pip install -e ".[dev]"
py -m compileall -q app.py src tests
py -m pytest -q
py -m streamlit run app.py
```

- [ ] Full dependency-backed tests pass; report exact count and warnings; no skipped core tests.
- [ ] Browser title scrolls away but three native tabs stay sticky; buttons do not cover charts or toolbar; icons/labels readable; System/Light/Dark all readable.
- [ ] Settings accessible from sidebar on every tab; reset and persistence work.
- [ ] Historian-only signals/provenance hidden in KPIs and Analytics; restored with the previous signal selection after tab switch.
- [ ] Primary batch, overlays and tab selection remain unchanged when switching tabs; Previous/Next work; comparison selection does not change primary.
- [ ] Inspector Left/Top/Right, Pin/Unpin, Close, Make Primary, click selection and fallback controls work; no overlap when narrow.
- [ ] Compare 2–6 unique batches; verify units, coverage, median, zero/missing differences and precision CSV with representative batch/KPI cases.
- [ ] Historian overlays show primary prominently and distinct colors/dashes; original elapsed time/source values/gaps, CSV and standalone HTML exports preserved.
- [ ] Ranking ascending/descending, missing values last, Primary/Inspected labels and CSV export correct.
- [ ] Process summaries mean/min/max/final correct against source records; count-based coverage shown; no unverified units promoted.
- [ ] Process/KPI pair count and Pearson/Spearman match independent calculations; constant/insufficient values show undefined; click and fallback inspector work; CSV includes metadata and precision.
- [ ] Existing Analytics distribution, statistical summary (closed by default), KPI relationships and exports still work.
- [ ] Source `data/batches.csv`, `data/statistics.csv`, `data/variable_metadata.csv`, `output/*.parquet`, and `output/manifest.json` unchanged; manifest verification works.

**Never mark PASS solely from Linux compile/unit tests.** Record Windows version, Python/Streamlit versions, results and UI observations in `PROJECT_STATE.md` when accepted.
