# IndPenSim Analytics

**V1.0 portfolio release candidate — pending final GitHub review**  
A local, read-only Python analytics portfolio application for examining batches from the IndPenSim industrial-scale **simulated** penicillin fermentation benchmark. The authoritative dataset is public under CC BY 4.0, but the exact preprocessed RC1 CSV lineage remains unverified; **this repository ZIP contains no source CSVs or derived Parquet data.** See [data licensing and acquisition](docs/DATA_LICENSE_AND_ATTRIBUTION.md).

## What it demonstrates

A reproducible process-data pipeline, stable batch identities, source-traceable engineering metrics, exploratory batch-to-batch comparisons, provenance checks, and interactive technical visualization. This is a portfolio demonstration, not a qualified manufacturing decision-support system.

| Area | Existing functionality |
|---|---|
| **Batch Historian** | Original elapsed-time traces, overlays, source-backed inspection, windowing, sparse samples and null gaps; CSV and standalone HTML export |
| **Engineering KPIs** | 11 documented descriptive and source-reported batch metrics; fleet median comparisons, coverage and precise CSV exports |
| **Exploratory analytics** | Univariate distributions, relationships, process variability and relative phase summaries |
| **PCA** | Complete-case standardized batch-feature matrix; explained variance, scores, coefficients and contributions |
| **Batch similarity** | Nearest batches by Euclidean distance in selected standardized feature space |
| **Hierarchical clustering** | SciPy Ward linkage, aligned dendrogram and heatmap, exploratory groupings |
| **Batch Profiles** | Standardized feature profiles, original values and cohort-relative comparison |
| **Data Quality** | Missingness, eligibility, source-row coverage, units and lineage/provenance warnings |
| **Interface** | Native-theme Streamlit dashboard; Plotly charts, inspector and source-supported selections |

## Architecture

`data/*.csv` → Pandas validation/batch reconstruction (`src/validate_data.py`, `src/ingest.py`) → compressed Parquet and SHA-256 `output/manifest.json` → parameterized, read-only DuckDB query layer (`src/query.py`) → NumPy/Pandas/SciPy analytical modules → Streamlit (`app.py`) / Plotly → CSV and standalone HTML exports. `data/variable_metadata.csv` contains curated display classifications with explicit verification status. No external database service or credentials required.

## Windows PowerShell installation and run

Tested commands against filenames/entry points in RC1; **fresh Windows execution requires user verification**. Python **3.11+** and PowerShell:

```powershell
git clone https://github.com/sbinc028/indpensim-analytics.git
cd indpensim-analytics
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Alternatively, download this ZIP, extract it, and use `cd` to enter the `indpensim-analytics` directory rather than running `git clone`.

**Data prerequisite (not bundled):** Obtain `batches.parquet` and `statistics.parquet` from the [IndPenSim folder of the Golden Batch Sentinel Data distribution](https://huggingface.co/datasets/foundation-models/golden-batch-sentinel-data/tree/main/indpensim). The files must match the SHA-256 hashes in `scripts/prepare_hf_data.py`. Put both in a separate local folder (e.g. `C:\IndPenSim-source`). Run:

```powershell
python scripts/prepare_hf_data.py --source C:\IndPenSim-source --destination data
```

The owner completed Windows conversion, ingestion and 105 regression tests successfully. Exact CSV byte identity with historical RC1 files is not claimed; run the existing validation, ingestion and regression suite below before relying on results. See [dataset provenance](docs/DATA_LICENSE_AND_ATTRIBUTION.md). Do not commit raw/converted data to Git.

```powershell
python src/validate_data.py --batches data/batches.csv --statistics data/statistics.csv --output docs/validation_summary.json
python src/ingest.py --batches data/batches.csv --statistics data/statistics.csv --output output
python -m streamlit run app.py
```

Validation and ingestion will fail safely if the required source inputs are missing or invalid. Preserve source order and originals. Ingestion writes `output/observations.parquet`, `output/batches.parquet`, `output/manifest.json` with hashes. `output/` is ignored by Git.

## Test and engineering evidence

With RC1-matching inputs and fully installed dependencies:

```powershell
python -m pytest -q
python -m pytest -q tests/test_rc1_independent.py
python -m compileall -q app.py src tests scripts
python -m scripts.benchmark_rc1
```

The **unchanged private RC1 baseline** ran in this Linux build environment: **99 passed, 5 skipped, 0 failed**; compilation passed. Five tests were skipped because DuckDB and/or PyArrow were unavailable here. Those are **not publication-ready full-dependency results**, and a data-excluded ZIP cannot run the full tests until matching inputs/output are restored. The user reports that Windows engineering validation and local graphical acceptance were completed before this packaging request; this build process did not reproduce a Windows session or receive a detailed accepted test transcript.

See [independent validation](docs/ENGINEERING_VALIDATION_RC1.md) and [final verification status](docs/RELEASE_VERIFICATION_V1.md). RC1 references independently check 1,100 KPI values across 100 batches, PCA via covariance eigendecomposition, 100×100 Euclidean distances, Ward clustering and provenance integrity. Other legacy tests remain regressions. Numerical agreement is **not** metrological certification.

## Scientific limits

The data are **simulator-generated**, not measured plant batches. PCA, similarity, relationships and hierarchical clustering are exploratory and **do not establish causality, batch quality, biological phase truth, validated monitoring, predictive capability or process optimization**. Feature scaling and complete-case selection affect results. Unverified and provisional engineering units are identified, not silently certified. Historical source-CSV mapping, ambiguous source fields, and unverified harvest quantities remain documented in [data validation](docs/DATA_VALIDATION.md), [unit audit](docs/UNIT_VALIDATION_V04.md) and [methods](docs/MULTIVARIATE_METHODS_V09.md).

## Screenshots

Actual screenshots captured during local Windows acceptance (click to view full size):

| Historian | Engineering KPIs | PCA |
|---|---|---|
| ![Batch Historian](docs/screenshots/batch-historian.webp) | ![Engineering KPIs](docs/screenshots/engineering-kpis.webp) | ![PCA](docs/screenshots/pca.webp) |

| Similarity | Hierarchical clustering | Data Quality |
|---|---|---|
| ![Batch Similarity](docs/screenshots/batch-similarity.webp) | ![Hierarchical clustering](docs/screenshots/hierarchical-clustering.webp) | ![Data Quality](docs/screenshots/data-quality.webp) |

See [portfolio demo](docs/PORTFOLIO_DEMO.md) for the recommended walkthrough.

## Source tree

```text
app.py                 Streamlit entrypoint
src/                   ingestion, validation, queries, analytics and UI helpers
tests/                 regression and independent engineering tests
scripts/               repeatable RC1 benchmark
data/variable_metadata.csv  curated, versioned metadata (not batch data)
docs/                  architecture, scientific methods, validation, acceptance, demo
pyproject.toml          Python package metadata/dependencies
PROJECT_STATE.md        version history and current publication status
.gitignore             local data, output, caches and build exclusions
```

## Source, license and citations

**Original data:** Stephen Goldrick (2019), *Data for: Modern day monitoring and control challenges outlined on an industrial-scale benchmark fermentation process*, [Mendeley Data DOI 10.17632/pdnjz7zz5x.1](https://doi.org/10.17632/pdnjz7zz5x.1), CC BY 4.0. Associated article: Goldrick et al. (2019), [DOI 10.1016/j.compchemeng.2019.05.037](https://doi.org/10.1016/j.compchemeng.2019.05.037).

**Data preparation distribution:** [Golden Batch Sentinel Data / IndPenSim (Hugging Face)](https://huggingface.co/datasets/foundation-models/golden-batch-sentinel-data/tree/main/indpensim). The two local Parquet inputs were SHA-256 matched to the expected source hashes, and the owner successfully prepared 113,935 batch rows and 100 statistics rows on Windows. Third-party distribution terms and source transformation details remain separately documented in [data attribution](docs/DATA_LICENSE_AND_ATTRIBUTION.md); source data are not bundled or sublicensed by this project.

**Application code:** [MIT](LICENSE), for original project code only; third-party data and libraries retain their own licenses. Copyright © 2026 Alessandro Montpetit.

## Windows acceptance evidence (owner-reported, 2026-12-21)

The owner ran `python scripts/prepare_hf_data.py --source data`, then ingestion and `python -m pytest -q` in a fresh extracted folder with dependencies installed: **105 passed, 0 failed, 15 Pandas compatibility warnings**. The first run had two failures because ingestion output files had not yet been generated; after ingestion all 105 passed. Screenshots above show the application running on Windows. This evidence is user-reported; the current packaging environment did not independently execute the Windows session.

The release candidate remains pending final GitHub content review and publication approval.
