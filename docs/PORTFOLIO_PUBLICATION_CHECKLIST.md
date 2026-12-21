# Public portfolio checklist

- [x] Confirm MIT copyright holder: Alessandro Montpetit.
- [ ] Obtain both original Hugging Face Parquet files and check their SHA-256 hashes.
- [ ] Run `python scripts/prepare_hf_data.py --source C:\IndPenSim-source --destination data` in a clean checkout.
- [ ] Run validation, ingestion, full pytest suite, and Streamlit on Windows. Compare expected batch counts and engineering validation report.
- [ ] Confirm upstream attribution/redistribution notices and screenshot rights.
- [ ] Capture real screenshots; add to `docs/screenshots/` and link from README.
- [ ] Only after acceptance, make GitHub repository public and tag `v1.0.0`.
