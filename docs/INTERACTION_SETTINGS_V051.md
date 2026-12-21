# V0.5.1 — Interactive UX and Settings

Status: **PARTIAL** until Windows graphical acceptance.

## Look → Hover → Select → Inspect

- **Look:** Compact KPI charts, Historian signals and descriptive statistics remain in the existing two tabs.
- **Hover:** Source-aware Plotly tooltips; source units and validation status remain explicit.
- **Single-point selection:** Streamlit Plotly `on_select='rerun'` with `selection_mode='points'` is used on KPI scatters and Historian. The source identity is carried in trace `customdata` (batch ID for KPI; batch ID and source row ID for Historian). Neither trace order nor batch ID chronology is used to infer sample identity.
- **Limit:** Plotly/Streamlit point *selection* is not a generic JavaScript click callback. Depending on device/Plotly interaction mode, click-to-select behavior can differ. Manual Windows validation is mandatory. Native `Inspect` fallback controls remain provided. Histogram bars and box-plot observations do not expose reliable batch-click mapping; the histogram offers an explicit interval selector instead. All interval membership is computed against the exact NumPy bin boundaries (last bin right-inclusive).
- **Inspector:** Single contextual view, not a separate page, default at right; Below/Hidden options. Batch, KPI, original Historian signal observation, and histogram interval. Explicit `Make primary batch` alone changes the globally selected batch.
- **Pin:** Automatic chart selections cannot overwrite a pinned inspector. Inspector action buttons can deliberately switch content even when pinned; they start unpinned.
- **Stale state:** Invalid batch/KPI/signal selections clear on rerun. Invalid histogram interval is guarded on render.
- **Tabs:** The native Historian/Analytics tabs remain. Streamlit tracked tabs (`on_change='rerun'`) are used to honor the optional clear-context-on-tab-switch behavior. This requires Streamlit >=1.55. Native System/Light/Dark appearance remains user-controlled.

## Settings (gear icon in header)

Preferences are `st.session_state` only; they reset in a new browser session. They do not alter source data, KPI calculations or CSV values.

| Group | Setting | Default |
|---|---|---|
| Layout | Inspector position | Right |
| Layout | Chart density | Compact |
| Layout | Auto-open on inspection | On |
| Charts | Marker size | Medium |
| Charts | Fleet median line | On |
| Charts | Gridlines | On |
| Charts | Detailed tooltips | On |
| Display | Display precision | 2 decimal places |
| Display | Expanded unit-validation detail | On |
| Display | Retain inspection across tabs | On |

Reset defaults restores all settings. When compact unit details are hidden, provenance remains accessible in metadata expanders. The underlying exports remain machine-readable and full precision.

## Statistical display

Histogram hover now reports the bin edges and count, rather than center alone. The statistical summary uses human-readable names and display-only rounding. Existing `statistical_summary`, box-plot conventions, KPi CSV and statistical CSV exports are unchanged. See `STATISTICAL_METHODS_V05.md`.

## Known constraints / manual acceptance

- `st.plotly_chart` selection triggers a Streamlit rerun; verify that selections do not unexpectedly reset graph zoom, tab, filters, or inspector state.
- Most dense Historian traces render as lines; individual raw values remain available via hover and explicit source-row inspection. On some displays clicking the line does not select a specific observation.
- The inspector is a fixed layout column, not a drag-resizable docking system. On a narrow viewport choose Below.
- A hidden inspector may still have an inspection context in session state; switching Right/Below reveals it.
- The app may requery one batch to show exact raw source observation after time-window changes; no interpolation or derived values.

## Tests

`tests/test_interaction.py` validates settings, pinning, stale-state rejection, source point mapping, exact histogram accounting, display precision vs CSV, and batch inspector integrity. The existing V0.5 tests remain unchanged.
