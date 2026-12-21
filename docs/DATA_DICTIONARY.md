# Data dictionary — V0.1

**Interpretation policy:** Proposed display names/categories are based only on CSV column headers and simple data profiling. **No variable units have been independently verified against the original simulator schema.** Header units are transcribed, not scientifically certified. Original column names are retained.

## Process observations (`batches.csv`)

| Original column | Proposed display name | Unit in CSV header | Category | Sampling | Missingness meaning | Confidence |
|---|---|---|---|---|---|---|
| `Time (h)` | Time | h | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Aeration rate(Fg:L/h)` | Aeration rate | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Agitator RPM(RPM:RPM)` | Agitator RPM | RPM | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Sugar feed rate(Fs:L/h)` | Sugar feed rate | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Acid flow rate(Fa:L/h)` | Acid flow rate | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Base flow rate(Fb:L/h)` | Base flow rate | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Heating/cooling water flow rate(Fc:L/h)` | Heating/cooling water flow rate | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Heating water flow rate(Fh:L/h)` | Heating water flow rate | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Water for injection/dilution(Fw:L/h)` | Water for injection/dilution | L/h | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Air head pressure(pressure:bar)` | Air head pressure | bar | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Dumped broth flow(Fremoved:L/h)` | Dumped broth flow | L/h | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Substrate concentration(S:g/L)` | Substrate concentration | g/L | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Dissolved oxygen concentration(DO2:mg/L)` | Dissolved oxygen concentration | mg/L | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Penicillin concentration(P:g/L)` | Penicillin concentration | g/L | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Vessel Volume(V:L)` | Vessel Volume | L | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Vessel Weight(Wt:Kg)` | Vessel Weight | Kg | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `pH(pH:pH)` | pH | pH | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Temperature(T:K)` | Temperature | K | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Generated heat(Q:kJ)` | Generated heat | kJ | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `carbon dioxide percent in off-gas(CO2outgas:%)` | carbon dioxide percent in off-gas | % | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `PAA flow(Fpaa:PAA flow (L/h))` | PAA flow | — | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `PAA concentration offline(PAA_offline:PAA (g L^{-1}))` | PAA concentration offline | — | laboratory measurement (inferred) | sparse (~15–26 per batch) | intentional sparse / verify | medium: header-derived, not source-verified |
| `Oil flow(Foil:L/hr)` | Oil flow | L/hr | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `NH_3 concentration off-line(NH3_offline:NH3 (g L^{-1}))` | NH_3 concentration off-line | — | laboratory measurement (inferred) | sparse (~15–26 per batch) | intentional sparse / verify | medium: header-derived, not source-verified |
| `Oxygen Uptake Rate(OUR:(g min^{-1}))` | Oxygen Uptake Rate | — | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Oxygen in percent in off-gas(O2:O2  (%))` | Oxygen in percent in off-gas | — | sensor / process variable (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Offline Penicillin concentration(P_offline:P(g L^{-1}))` | Offline Penicillin concentration | — | laboratory measurement (inferred) | sparse (~15–26 per batch) | intentional sparse / verify | medium: header-derived, not source-verified |
| `Offline Biomass concentratio(X_offline:X(g L^{-1}))` | Offline Biomass concentratio | — | laboratory measurement (inferred) | sparse (~15–26 per batch) | intentional sparse / verify | medium: header-derived, not source-verified |
| `Carbon evolution rate(CER:g/h)` | Carbon evolution rate | g/h | process state / calculated signal (unverified) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Ammonia shots(NH3_shots:kgs)` | Ammonia shots | kgs | control input (inferred) | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `Viscosity(Viscosity_offline:centPoise)` | Viscosity | centPoise | laboratory measurement (inferred) | sparse (~15–26 per batch) | intentional sparse / verify | medium: header-derived, not source-verified |
| `Fault reference(Fault_ref:Fault ref)` | Fault reference | Fault ref | metadata | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `0 - Recipe driven 1 - Operator controlled(Control_ref:Control ref)` | 0 - Recipe driven 1 - Operator controlled | Control ref | metadata | every 0.2 h | none observed | medium: header-derived, not source-verified |
| `1- No Raman spec` | 1- No Raman spec | — | metadata (unverified) | every 0.2 h | none observed | low |
| `Batch reference(Batch_ref:Batch ref)` | Batch reference | Batch ref | metadata (unverified) | every 0.2 h | none observed | low |
| `Batch ID` | Batch ID [unverified] | unknown | metadata (unverified) | every 0.2 h | none observed | low |
| `Fault flag` | Fault flag [unverified] | unknown | metadata (unverified) | every 0.2 h | none observed | low |

## Batch statistics (`statistics.csv`)

| Original column | Proposed display name | Unit in CSV header | Category | Sampling | Missingness meaning | Confidence |
|---|---|---|---|---|---|---|
| `Batch ref` | Batch ref | dimensionless ID | metadata | one per batch | none observed | medium: header-derived, not source-verified |
| `Penicllin_harvested_during_batch(kg)` | Penicllin_harvested_during_batch | kg (source header; suspect) | sensor / process variable (inferred) | one per batch | none observed | low |
| `Penicllin_harvested_end_of_batch (kg)` | Penicllin_harvested_end_of_batch | kg (source header; suspect) | sensor / process variable (inferred) | one per batch | none observed | low |
| `Penicllin_yield_total (kg)` | Penicllin_yield_total | kg (source header; suspect) | sensor / process variable (inferred) | one per batch | none observed | low |
| `Fault ref(0-NoFault 1-Fault)` | Fault ref | 0/1 | metadata | one per batch | none observed | medium: header-derived, not source-verified |

## Data engineering notes

- Raw CSV row order matters for inferred batch IDs; see ADR-001.
- `Fault reference` is a per-observation marker; statistics' `Fault ref` is a per-batch class. They are not interchangeable.
- Five offline columns have identical missing-data counts (111,873 missing each). Don't fill gaps or imply continuous readings.
- `Batch ID`, `Fault flag`, `Batch reference`, and `1- No Raman spec` are ambiguous in this derivative export.
- Source header spelling and abbreviations (including `Penicllin`, `concentratio`, `centPoise`, `Kg`, `L/hr`) are preserved exactly; normalized display labels require later review.
- Complete data types, ranges and missing counts are in `validation_summary.json`.

## V0.2 analytical fields

| Table | Column | Meaning | Verification |
|---|---|---|---|
| observations | `source_row_id` | 0-based original CSV record position (header excluded) | Derived; deterministic |
| observations | `canonical_batch_id` | 1-based batch number, incrementing on elapsed-time resets | Derived; provisional mapping |
| observations | `batch_elapsed_hours` | Unmodified source `Time (h)` value | Source header-based unit |
| batches | `canonical_batch_id` | Stats `Batch ref` join key, validated one-to-one | Derived; provisional mapping |
| batches | `source_row_start`, `source_row_end` | Inclusive 0-based record boundaries | Derived |
| batches | `observation_count` | Number of source rows for that batch | Derived |
| batches | `elapsed_start_hours`, `elapsed_end_hours` | First and last elapsed hours, not calendar time | Source header-based unit |
| batches | `source_quality_status` | Warning notice to consult V0.1 audit | Advisory |

Machine-readable display metadata: `data/variable_metadata.csv`. The 42 original columns plus three canonical observation fields are indexed. The CSV deliberately labels source-header units as **unverified**; downstream applications must not silently reinterpret these as validated physical units.

## V0.4 unit validation addendum

The V0.1 unit-table above is retained as the **historical source-header inventory**, not a statement of current verified-unit status. The current, column-level validation ledger is `data/variable_metadata.csv` (`unit_kind`, `unit_display`, `unit_evidence`, `verification_status`). See `docs/UNIT_VALIDATION_V04.md` for original-MATLAB evidence, unresolved aeration/heat/off-gas conflicts, and unverified harvest/yield statistics. See `docs/KPI_DEFINITIONS_V04.md` for complete KPI calculations and coverage rules.
