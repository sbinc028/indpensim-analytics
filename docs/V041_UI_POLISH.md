# V0.4.1 — KPI dashboard usability and formatting

## Presentation-only changes
- KPI cards, comparison captions, plot axes and hover text use human-readable decimals with grouping separators. No exponent notation. Numeric source and exported CSV unchanged.
- Column headers label all eleven KPIs with verified/displayable metadata units, or `Unit unverified` when unresolved. Mean pH is dimensionless and labeled `Mean pH`.
- One to four KPI charts appear in a two-column grid. Each retains its own physical-unit axis, batch IDs, full-fleet median dashed line and selected-batch highlighting.
- Primary batch bars and table rows have a blue tint, additional selected batches green, others neutral. Table primary/overlay labels remain distinguishable even when shading is unavailable. Transparent tints adapt to the current page background.
- Explicit KPI sort order acts on numeric values before conversion to display strings. Streamlit table sorting remains available; highlight tags are tied to batch ID.
- No changes to KPI calculations, analytical datasets, manifest, historian behavior, or unit verification classifications.

## Display precision

| KPI | Decimal places |
| --- | ---: |
| Duration | 1 |
| Observation count | 0 |
| Penicillin (peak/final) | 2 |
| Vessel volume | 0 |
| Mean pH | 2 |
| Mean temperature | 2 |
| Peak offline biomass | 2 |
| Source-reported yield / harvested | 0 |

CSV exports remain unchanged numeric values with `%.17g` float serialization from V0.4. Missing numeric values display `N/A`, while CSV exports preserve blanks. Hover text exposes full float representation in decimal notation.

## Local verification still required

- Native Streamlit light/dark: colored bars, row shading, readable text, table styling.
- Four charts fit in 2×2 grid; changing primary and overlays keeps selected KPI choices.
- Median reference, hover content, units and X/Y axes for different KPI units.
- Sort ascending/descending, then click native table sort headers: primary/overlay markers follow ID.
- Download KPI CSV and confirm numeric values are unchanged; historian overlays/HTML/CSV still work.

**Release status:** PARTIAL until Windows dependency-backed tests and graphical verification.
