# V0.6 — UX refinement and navigation

Status: **PARTIAL** until Windows acceptance. Extends, does not replace, `INTERACTION_SETTINGS_V051.md`.

## Navigation

Native tracked Streamlit tabs: 📈 Historian (existing time-series), 🎛️ KPIs (cards, fleet comparison, full-fleet table, coverage and KPI export), 📊 Analytics (univariate distributions, statistics, relationships, associated exports). All three render from one cached fleet KPI data source. The native active-tab styling is managed by Streamlit and the current System/Light/Dark theme; there is no injected CSS, new router, landing page or state store. Batch identity, overlays and pinned inspection are kept in session state. `retain_context=False` clears inspection on tab changes; `True` retains it.

## Inspector

Placement choices: **Left / Top / Right** (Right default). Left and Right are side columns sharing the tab width. Top is a native bordered horizontal strip before tab content; KPI details show selected value, fleet median and descriptive summary in parallel columns. Other inspector details remain scrollable/expandable; large batch coverage tables may still occupy substantial vertical space. Placement is independent of Close/Open. Auto-open, pin/unpin, explicit inspect, and Make primary use the existing state functions. Primary batch and inspected batch labels are distinct. The primary remains authoritative if it is simultaneously inspected.

The right-side default and settings reset remain session-scoped. Old saved Below/Hidden choices normalize to Right. No persistence file or database is created.

## Chart semantics

Fleet = muted, stronger-opacity circles; overlay = green diamonds; primary = blue stars; inspected (when different) = amber X. Shape, size and hover labels disambiguate selections without color alone. Source-backed IDs are used for all selectable points; batch ID numeric sequence is not chronological. KPI fleet median uses the original optional reference. Native Plotly and Streamlit themes retain light/dark compatibility.

## Limitations

- Streamlit `st.plotly_chart(on_select='rerun')` exposes point selection, not a guaranteed browser click event on all plot types. Explicit selection fallback remains in historian, KPIs and relationships.
- Hover/zoom behavior, inspector alignment on narrow Windows displays, dark/light/System styles and actual pointer selection require Windows visual verification.
- Sidebar Historian signal selectors remain labeled as tab-specific and separated from globally selected batch/overlays. They remain visible while on other tabs to avoid disrupting existing widgets and session state.
- CSV exports remain raw numeric precision even where tables show rounded values; existing numerical KPI formulas, manifest verification and data files are unchanged.
