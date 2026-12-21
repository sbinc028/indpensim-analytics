# ADR-003: Streamlit + Plotly for the local historian

**Status:** adopted V0.3. **Need:** interactive, inspectable charts, navigation, downloads, and minimal infrastructure using the existing Parquet/DuckDB boundary.

**Selected:** Streamlit for stateful local UI and built-in file downloads; Plotly for hover/legend/zoom and standalone HTML charts. Data selection and plot construction live in `src/historian.py`, separate from widgets in `app.py` and the unchanged SQL API in `src/query.py`.

**Considered:** Dash (more control but callback and layout overhead), Panel/Bokeh (extra dependency/UI complexity), desktop Qt (packaging burden), custom web framework (unnecessary).

**Tradeoffs:** Streamlit reruns app script on interactions; cache bounded by file signatures and selections, and query projection keeps work small. Native app theme cannot reliably be changed dynamically by a widget: light/dark setting controls Plotly charts only. Streamlit uses a local HTTP server but no database server or external service.
