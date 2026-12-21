# V0.8 workspace refinements

- Three existing native tabs retained; isolated CSS enlarges click targets and tab text and provides selected-tab emphasis. Native Streamlit tab DOM/CSS sticky positioning is browser-dependent and must be checked on Windows.
- Settings remains in persistent sidebar. Primary and previous/next remain prominent, overlay batches moved into a compact expander. Historian signal controls remain context-specific.
- Existing inspector placement and behavior retained; no new inspection kind or alternative navigation introduced. Existing source metadata/definitions preserved in expanders.
- Historian adds an optional exact-time fleet envelope expander, with localized band controls and a CSV export. Existing raw historian chart interaction is unchanged.
- Analytics adds separate process-phase and variability sections with local signal/boundary controls, source-unit status and exports.
- No extra dependencies, new storage, global CSS theme overrides, or changes to KPI formulas. Native theme is still Streamlit-controlled.
