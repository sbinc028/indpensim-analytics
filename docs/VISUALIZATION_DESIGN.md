# V0.3 historian visualization decisions

**UI:** a compact Streamlit sidebar provides primary batch, previous/next navigation, up to five comparison batches, searchable multi-variable selection, and native Streamlit display theme. The primary panel shows validated batch counts/elapsed duration, a raw metadata expander, a time-window selector, one Plotly trend per selected variable, and CSV/HTML downloads.

**Time:** elapsed-time hours from the source, not wall clock. Overlay traces share zero-relative source batch elapsed times, without realignment or interpolation. Selector bounds derive from chosen batches. No production dates are synthesized.

**Measurement fidelity:** nulls stay null and Plotly `connectgaps=False`; sparse measurements appear as markers. The sparse rule (`<= max(12, 15% of window observations)` non-null values) is visualization-only and does not change exports. Hover shows source row. Batch IDs are time-reset reconstructions, not source `Batch ID` values. Source row IDs provide traceability.

**Units/categories:** curated metadata is read verbatim. Source-header units are explicitly **unverified**; absent/unknown units display `Unit unverified`. Category inferences are not treated as certified classifications. No measured-vs-simulated distinctions are guessed. One variable per graph avoids mixed units. No silent conversions.

**Colors and accessibility:** six distinct, stable per-batch colors are reinforced with explicit trace names and hover labels; native Plotly legend toggles traces. Light is chart default, dark chart theme optional; Streamlit app-wide theme remains controlled by the user's own Streamlit config. Zoom/pan/reset use Plotly built-in toolbar.

**Performance:** filters execute through existing DuckDB functions; only requested variables, batches, and time windows are retrieved. Max 6 overlay batches. Streamlit data cache is keyed by file signature plus exact selections. No downsampling, smoothing, or imputation. Full queried rows export as UTF-8 CSV. Chart HTML is self-contained and download includes Plotly JS.

**Limitations:** external dataset license and physical units unverified; local graphical startup/user testing required; no domain-specific setpoint or sensor ontology; charts are simulation views, not control-system certified records. Source/output hashes are checked against V0.2 manifest before visualization (cached by file size and mtime).

## V0.3.1 UI refinement
- Sidebar multiselect shows only human-readable signal names; expand **Signal metadata / provenance** for original source columns, header units, inferred categories and verification status.
- Y-axis reads `Unit unverified` unless metadata explicitly marks units VERIFIED. No current source-header units are considered verified.
- Light/dark selection is **chart-only**; plot background, paper, font and grids change. Streamlit shell theme is controlled by Streamlit's own settings.
- Charts are 280 px high with compact margins. This retains separate axes and no interpolation/downsampling.

## V0.3.2 native appearance and sidebar
- The native Streamlit top-right appearance menu controls light/dark; the custom chart-only radio has been removed. `st.context.theme.type` is read each rerun (Streamlit >=1.46).
- Figures use explicit contrasting Plotly templates/backgrounds/text/grid colors; `st.plotly_chart(theme=None)` avoids frontend styling overrides. Light is the configured default, with user-selected dark mode supported. Chart height stays 280 px.
- Application accent `#2563eb` is configured with supported `.streamlit/config.toml`, not CSS.
- The selector abbreviates only `Dissolved oxygen concentration` to `Dissolved oxygen`; full signal names, unverified units, and source details remain in the metadata expander.
- UI verification caveat: test native appearance switching and state persistence in a local browser; automated tests verify Python Plotly styling and all data behaviors, not rendered pixels.

## V0.3.3 native theme compatibility
- No app-local `.streamlit/config.toml` is packaged; the user selects System/Light/Dark through native Streamlit settings.
- Plotly figure construction does not set template, background, font, or grid colors. Streamlit's `st.plotly_chart` default theme supplies those colors at render time. Blue trace styling and 280px chart heights are preserved.
- Standalone HTML uses Plotly's environment/default theme, not Streamlit's application theme; its appearance may differ.
- Native theme switching must be checked in the user's browser.
