# Windows verification — V1.0 publication candidate

User reports Windows engineering validation and browser acceptance completed before the GitHub-packaging request. **This packaging environment cannot independently verify that historical session; no acceptance log or screenshots were supplied.** The original RC1 checklist is not retroactively marked as executed by this build.

From extracted project directory in PowerShell, after obtaining and validating the exact RC1-compatible data (see `docs/DATA_LICENSE_AND_ATTRIBUTION.md`):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python src/validate_data.py --batches data/batches.csv --statistics data/statistics.csv --output docs/validation_summary.json
python src/ingest.py --batches data/batches.csv --statistics data/statistics.csv --output output
python -m pytest -q
python -m pytest -q tests/test_rc1_independent.py
python -m compileall -q app.py src tests scripts
python -m streamlit run app.py
```

- [ ] Record clean Windows install, Python version and dependency resolution; confirm source hashes/lineage.
- [ ] Confirm complete no-unexpected-skip suite, including decoded Parquet comparison, and record warnings.
- [ ] Reconfirm Historian ranges, overlays, sparse gaps and exports; KPIs/coverage and CSV.
- [ ] Reconfirm Analytics, PCA, similarity, clustering, profiles and Data Quality; inspector and settings.
- [ ] Reconfirm System / Light / Dark themes, interaction fallback controls and exported HTML rendering.
- [ ] Capture real screenshots and measured responsiveness if claiming performance.
- [ ] Confirm code/data rights and GitHub publication approval separately from technical acceptance.

**Publication blocked** until the gate checklist in `docs/RELEASE_VERIFICATION_V1.md` is satisfied.
