# V0.7 — UX changes

- Navigation: existing Streamlit tabs (`Historian`, `KPIs`, `Analytics`) retained, no fourth tab. Minimal CSS enlarges native tabs and attempts sticky positioning; theme colors come from Streamlit CSS variables. Verify real browser behavior (especially scrolling/obscuring) before PASS.
- Settings: accessible at the top of sidebar; no new configuration framework. Existing inspector placement, auto-open, display preferences, reset and session state remain.
- Sidebar: global primary batch, prev/next and overlays always visible; Historian-only signal and provenance controls conditionally shown. Historian signal selection has a separate session-state shadow for tab preservation.
- Inspector: existing Left/Top/Right layout, Pin/Unpin, Close, Make Primary and click/fallback interactions preserved. Primary and inspected identities are labeled in existing layouts.
- Analytics: distribution statistical summary now collapsed by default. KPI relationship section and exports retained.
- Historian: selected batch order still primary then overlays, maximum six, same source values/elapsed time; primary line wider and overlays use distinguishable patterns. No interpolation or smoothing.

## Manual UX risk

Streamlit native tab state and sticky layout are browser/runtime-dependent. In particular, the active tab must be reflected on the next rerun to conditionally render sidebar controls. Confirm that changing tabs preserves selected Historian signals, primary batch and inspector context. If tab selector state differs across Streamlit versions, log exact version and screenshots before acceptance.
