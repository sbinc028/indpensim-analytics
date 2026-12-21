# V0.4 unit-label audit (2026-12-20)

Source of truth for the display audit: `data/variable_metadata.csv` (45 entries: 42 raw observation fields and three derived fields; five batch-statistics fields are included in the 42 original metadata count). `unit_kind` classifies physical/dimensionless/categorical/identifier; `verification_status` tracks evidence strength; `unit_display` is for verified display, with provisional units retained only as proposed metadata. The unmodified `unit_header_unverified` column remains source-provenance evidence.

## Evidence and conservative decisions

- **Primary simulator code (MATLAB original):** https://www.mathworks.com/matlabcentral/mlc-downloads/downloads/submissions/49041/versions/3/previews/IndPenSim/html/indpensim.html — parameter/state definitions and hours-based simulation timing. Entries labelled `VERIFIED` match named simulator symbols and published physical units; this validates labels against the code definition, **not** independently the measurement chain behind the derivative CSV.
- **Independent port/notes (secondary, not authoritative for this export):** https://penicillium.readthedocs.io/en/latest/variables/ — documents off-gas conventions, aeration and heat quirks and similar lab-channel units. The derivative dataset's exact export/conversion path has not been independently confirmed.
- pH has **no physical unit**; the conventional label is `pH`. Elapsed time is in hours. Source-statistic `kg` in `statistics.csv` cannot be trusted as written: e.g. Batch 1 yield is `2786400`, while publications describe industrial yields in the thousands of kg. **Do not divide or reinterpret these figures without establishing their conversion history.** All three yield/harvest values are source-reported, unit unverified.
- **Conflicting unit labels retained unverified:** `Fg` CSV `L/h`, MATLAB `m³/min` (also duplicated ambiguous `L/s` in MATLAB's input-comment block); `Q` CSV/MATLAB `kJ` vs port `MJ`; off-gas `O2` CSV/MATLAB `%` vs port fraction. No implicit scale conversions.
- `OUR` and `CER` are marked **provisional** (source header and secondary docs); do not use for material balances without validation.
- Offline measurements are sparse and provisional when only the CSV header supports unit mapping.
- Source codes, flags, IDs and ambiguous `Batch ID` / `Fault flag` are classified as nonphysical **without claiming to validate their semantics**.

## UI policy

- `VERIFIED` physical units display; `PROVISIONAL` physical units show `Unit unverified` on axes, and proposed units/evidence appear in metadata.
- Dimensionless pH shows `pH` (not an invented physical unit); identifiers show `Identifier`; categorical channels show `Category`.
- Derived source-row ID is mechanically verified; canonical batch ID semantics remain provisional.
- Exact source values, raw filenames, Parquet checksums, and statistical records remain unchanged.

## Remaining limitations

No direct export-schema provenance showing original MATLAB version and postprocessing was bundled. For a stronger end-to-end unit certificate, compare the generator-export script and official dataset schema with the derivative CSV, then check suspicious columns at measurement scale. This work is explicitly **not** included in V0.4.
