"""IndPenSim V0.10: historian and batch analytics. Run: py -m streamlit run app.py"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from src.historian import (DEFAULT_VARIABLES, MAX_OVERLAY_BATCHES, csv_bytes, display_label, short_label,
                           make_chart, neighbor, observation_variables, ordered_batches,
                           retrieve, unit_label, validate_selection)
from src.query import get_variable_metadata, list_batches, get_analytics_observations
from src.analytics import METRICS, SIGNALS, calculate_kpis, fleet_comparison, export_csv
from src.kpi_display import format_number, kpi_unit, kpi_label, formatted_table, highlight_rows
from src.kpi_scatter import scatter_chart
from src.kpi_relationships import (paired_observations, correlation_statistics, paired_export, relationship_chart)
from src.batch_diagnostics import (comparison_table, rank_batches, signal_summaries,
                                   process_kpi_pairs, diagnostics_export, full_precision_csv)
from src.batch_statistics import (statistical_summary, histogram_chart, box_chart, summary_csv, histogram_counts)
from src.process_variability import (phase_summaries, within_batch, between_batch,
                                     exact_time_envelope, full_precision_csv as variability_csv)
from src.interval_inspection import interval_summary, selection_bounds
from src.multivariate_view import render as render_multivariate
from src.interaction import (defaults, normalize_settings, inspect, force_inspect,
                             valid_inspection, selected_scatter_batch, selected_signal_record, adaptive_display_number, exact_observation_choices,
                             histogram_members, batch_inspector, display_number)

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'output'
META = ROOT / 'data' / 'variable_metadata.csv'
st.set_page_config(page_title='IndPenSim Analytics', page_icon='📈', layout='wide', initial_sidebar_state='expanded')


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


@st.cache_data(show_spinner=False)
def verify_outputs(signature: tuple) -> None:
    """Verify output integrity before querying; cached until file sizes/mtimes change."""
    manifest = json.loads((OUTPUT / 'manifest.json').read_text(encoding='utf-8'))
    # Honor actual V0.2 manifest's hash schema; never bypass when absent.
    outputs = manifest.get('outputs', {})
    for name in ('observations.parquet', 'batches.parquet'):
        actual = sha256(OUTPUT / name)
        reference = outputs.get(Path(name).stem)
        if isinstance(reference, dict):
            reference = reference.get('sha256')
        if reference is None:
            raise ValueError(f'Manifest does not provide a SHA-256 for {name}; inspect manifest schema')
        if actual != reference:
            raise ValueError(f'Output SHA-256 mismatch: {name}; rerun ingestion')


@st.cache_data(show_spinner=False)
def batches_cache(signature: tuple):
    return list_batches(OUTPUT)


@st.cache_data(show_spinner=False)
def metadata_cache(signature: tuple):
    return get_variable_metadata(META)


@st.cache_data(show_spinner=False, max_entries=30)
def sample_cache(signature: tuple, batches: tuple[int, ...], variables: tuple[str, ...], start: float, end: float):
    return retrieve(OUTPUT, list(batches), list(variables), start, end)


@st.cache_data(show_spinner=False, max_entries=2)
def analytics_cache(signature: tuple):
    data = get_analytics_observations(OUTPUT, list(SIGNALS))
    stats = list_batches(OUTPUT)
    return calculate_kpis(data, stats)


@st.cache_data(show_spinner=False, max_entries=12)
def signal_cache(signature: tuple, variable: str):
    # Project only the selected signal; preserve source row and elapsed time.
    return get_analytics_observations(OUTPUT, [variable])


@st.cache_data(show_spinner=False, max_entries=8)
def multivariate_signal_cache(signature: tuple, variables: tuple[str, ...]):
    return get_analytics_observations(OUTPUT, list(variables))


if 'ux_settings' not in st.session_state:
    st.session_state.ux_settings = defaults()
if 'inspection' not in st.session_state:
    st.session_state.inspection = None
if 'inspector_open' not in st.session_state:
    st.session_state.inspector_open = False

@st.dialog('Display & interaction settings')
def settings_dialog():
    current = normalize_settings(st.session_state.ux_settings)
    st.markdown('**Layout**')
    current['inspector_position'] = st.radio('Inspector position', ['left', 'top', 'right'],
                                             index=['left', 'top', 'right'].index(current['inspector_position']), horizontal=True)
    current['chart_density'] = st.segmented_control('Chart density', ['compact', 'comfortable'],
                                                   default=current['chart_density'])
    current['auto_open'] = st.toggle('Automatically open inspector', value=current['auto_open'])
    st.markdown('**Charts**')
    current['marker_size'] = st.segmented_control('Marker size', ['small', 'medium', 'large'],
                                                  default=current['marker_size'])
    current['fleet_median'] = st.toggle('Show fleet median', value=current['fleet_median'])
    current['gridlines'] = st.toggle('Show gridlines', value=current['gridlines'])
    current['detailed_hover'] = st.toggle('Detailed hover tooltips', value=current['detailed_hover'])
    st.markdown('**Display**')
    current['precision'] = st.segmented_control('Displayed decimals', [2, 3, 4], default=current['precision'])
    current['unit_details'] = st.toggle('Expanded unit-validation details', value=current['unit_details'])
    current['retain_context'] = st.toggle('Retain inspection across tabs', value=current['retain_context'])
    st.caption('Native Streamlit menu controls System / Light / Dark. CSV precision never changes.')
    left, right = st.columns(2)
    with left:
        if st.button('Reset defaults', use_container_width=True):
            st.session_state.ux_settings = defaults()
            st.rerun()
    with right:
        if st.button('Apply settings', type='primary', use_container_width=True):
            st.session_state.ux_settings = normalize_settings(current)
            st.rerun()


def restore_view_state(key: str) -> None:
    """Restore a previously rendered widget choice after Streamlit widget cleanup."""
    shadow = f'_persistent_{key}'
    if key not in st.session_state and shadow in st.session_state:
        st.session_state[key] = st.session_state[shadow]


def save_view_state(key: str) -> None:
    st.session_state[f'_persistent_{key}'] = st.session_state.get(key)

st.markdown('**IndPenSim | Process Analytics**')
settings = normalize_settings(st.session_state.ux_settings)

def set_inspection(kind, *, explicit=False, **payload):
    previous = st.session_state.inspection
    new = force_inspect(kind, **payload) if explicit else inspect(previous, kind, **payload)
    if new != previous:
        st.session_state.inspection = new
        if settings['auto_open']:
            st.session_state.inspector_open = True


st.caption('Simulated fermentation · batch-relative elapsed time · original source values preserved')
required = [OUTPUT / 'observations.parquet', OUTPUT / 'batches.parquet', OUTPUT / 'manifest.json', META]
missing = [p for p in required if not p.exists()]
if missing:
    st.error('Analytical files missing. Run ingestion from the project root first:')
    st.code('py src/ingest.py --batches data/batches.csv --statistics data/statistics.csv --output output')
    st.stop()
try:
    signature = tuple((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in required)
    verify_outputs(signature)
    batches = batches_cache(signature)
    metadata = observation_variables(metadata_cache(signature))
    ids = ordered_batches(batches)
except Exception as exc:
    st.error(f'Unable to load verified analytical files: {exc}')
    st.stop()
if not ids or metadata.empty:
    st.error('No batches or observations to display.')
    st.stop()

if st.session_state.get('_pending_primary') in ids:
    st.session_state.batch_id = st.session_state.pop('_pending_primary')
if st.session_state.get('batch_id') not in ids:
    st.session_state.batch_id = ids[0]
names = {r.source_column: short_label(r) for _, r in metadata.iterrows()}
signals = list(names)
with st.sidebar:
    if st.button('⚙️ Settings', help='Display and interaction settings', use_container_width=True):
        settings_dialog()
    st.markdown('**Global · Batches**')
    c1, c2 = st.columns(2)
    with c1:
        if st.button('← Previous', use_container_width=True):
            st.session_state.batch_id = neighbor(ids, st.session_state.batch_id, -1)
    with c2:
        if st.button('Next →', use_container_width=True):
            st.session_state.batch_id = neighbor(ids, st.session_state.batch_id, 1)
    st.selectbox('Primary batch', ids, key='batch_id', format_func=lambda v: f'Batch {v:03d}')
    if st.button('Inspect primary batch', use_container_width=True):
        set_inspection('batch', explicit=True, batch_id=st.session_state.batch_id)
    if st.session_state.inspection is not None and not st.session_state.inspector_open:
        if st.button('Show Inspector', use_container_width=True, key='reopen_inspector'):
            st.session_state.inspector_open = True
            st.rerun()
    with st.expander('Batch overlays', expanded=False):
        comparison = st.multiselect('Batch overlays (max 5)',
                                [v for v in ids if v != st.session_state.batch_id],
                                max_selections=MAX_OVERLAY_BATCHES - 1, key='batch_overlays')
    selected = [st.session_state.batch_id, *comparison]
    if st.session_state.get('active_analysis_tab', '📈 Historian') in ('📈 Historian', None, 0):
        if 'historian_variables' not in st.session_state and '_saved_historian_variables' in st.session_state:
            st.session_state.historian_variables = [v for v in st.session_state._saved_historian_variables if v in signals]
        st.markdown('**Historian · Signals**')
        default_variables = [x for x in DEFAULT_VARIABLES if x in signals]
        if not default_variables:
            default_variables = signals[:2]
        selected_vars = st.multiselect('Process variables', signals, default=default_variables,
                                       key='historian_variables', format_func=lambda name: names[name])
        with st.expander('Signal metadata / provenance'):
            details = metadata.loc[metadata.source_column.isin(selected_vars),
                                   ['display_name', 'unit_header_unverified', 'category_inferred',
                                    'verification_status', 'unit_kind', 'unit_evidence', 'source_column']].copy()
            details.insert(1, 'Displayed unit', [unit_label(row) for _, row in details.iterrows()])
            details = details.rename(columns={'display_name': 'Signal',
                                              'unit_header_unverified': 'Source header unit (unverified)',
                                              'category_inferred': 'Source category (inferred)',
                                              'verification_status': 'Verification',
                                              'unit_kind': 'Quantity type', 'unit_evidence': 'Unit evidence',
                                              'source_column': 'Source column'})
            st.dataframe(details, hide_index=True, use_container_width=True)
        st.session_state._saved_historian_variables = list(selected_vars)
        st.caption('Separate Y-axes; no interpolation or downsampling.')

selected_vars = st.session_state.get('historian_variables', st.session_state.get(
    '_saved_historian_variables', [x for x in DEFAULT_VARIABLES if x in signals]))

def render_inspector(horizontal=False):
    item = st.session_state.inspection
    st.markdown('**Inspector**' if horizontal else '#### Inspector')
    first, second = st.columns([1, 1] if not horizontal else [1, 5])
    with first:
        if st.button('Close', key='close_inspector'):
            st.session_state.inspector_open = False
            st.rerun()
    with second:
        if st.button('Unpin' if item and item.get('pinned') else 'Pin',
                     disabled=item is None, key='pin_inspector'):
            st.session_state.inspection = {**item, 'pinned': not item.get('pinned', False)}
            st.rerun()
    if item is None:
        st.info('Select a point or use an Inspect control to view details.')
        return
    kind, payload = item['kind'], item['payload']
    if item.get('pinned'):
        st.caption('Pinned · chart selections will not replace this view')
    kpis, coverage = analytics_cache(signature)
    unit_metadata = metadata_cache(signature)
    precision = settings['precision']
    if kind == 'interval':
        bid, variable = payload['batch_id'], payload['signal']
        info = metadata.loc[metadata.source_column == variable].iloc[0]
        st.markdown(f'**Batch {bid:03d} · {names[variable]}**')
        st.caption(f'Unit: {unit_label(info)} · batch-relative elapsed hours')
        full = signal_cache(signature, variable)
        source = full.loc[full.canonical_batch_id == bid]
        a, b = float(payload['start']), float(payload['end'])
        report = interval_summary(source, variable, a, b)
        full_report = interval_summary(source, variable,
            float(source.batch_elapsed_hours.min()), float(source.batch_elapsed_hours.max())) if not source.empty else None
        st.write(f'Selection: **{a:.6g} → {b:.6g} h** · duration **{b-a:.6g} h**')
        if report['valid_count']:
            st.caption(f"Observed finite: {report['first_time']:.6g} → {report['last_time']:.6g} h (not selection edges)")
        for keys in [('mean', 'minimum', 'maximum'), ('sample_sd', 'range', 'valid_count')]:
            cols = st.columns(3)
            for col, field in zip(cols, keys):
                col.metric(field.replace('_', ' ').title(),
                    str(report[field]) if field == 'valid_count' else adaptive_display_number(report[field], precision))
        st.write('First / Last:', adaptive_display_number(report['first'], precision), '/',
                 adaptive_display_number(report['last'], precision))
        st.caption(f"Valid / available observations: {report['valid_count']} / {report['eligible_count']} · "
                   f"coverage: {adaptive_display_number(report['coverage_pct'], precision)}% (count-based)")
        with st.expander('Compare to full batch'):
            if full_report:
                st.dataframe(pd.DataFrame([{'Scope': 'Selection', **report},
                                           {'Scope': 'Full batch', **full_report}]),
                             hide_index=True, use_container_width=True)
        with st.expander('Unit validation and source provenance'):
            st.dataframe(info.to_frame('Value'), use_container_width=True)
            st.caption('Original observations; no interpolation or time weighting. Source row ID breaks equal-time ties.')
        if st.button('Make primary batch', key='interval_promote'):
            st.session_state['_pending_primary'] = bid
            st.rerun()
    elif kind == 'batch':
        bid = payload['batch_id']
        st.markdown(f'**Batch {bid:03d}**' + (' · Primary' if bid == st.session_state.batch_id else ' · Inspected'))
        bmeta = batches.loc[batches.canonical_batch_id == bid].iloc[0]
        st.caption(f"{int(bmeta.observation_count):,} source observations")
        report = batch_inspector(kpis, coverage, bid, unit_metadata)
        st.dataframe(pd.DataFrame([{'KPI': r['name'], 'Value': display_number(r['value'], precision),
                         'Unit': r['unit'], 'Δ median (%)': display_number(r['percent_delta'], precision),
                         'Valid': r['valid_count']} for r in report]),
                         hide_index=True, use_container_width=True)
        if settings['unit_details']:
            st.caption('Units and availability reflect existing source metadata; no conversion.')
        if st.button('Make primary batch', key='promote_primary'):
            st.session_state['_pending_primary'] = bid
            st.rerun()
        with st.expander('Batch source metadata'):
            st.dataframe(bmeta.to_frame('Value'), use_container_width=True)
    elif kind == 'kpi':
        bid, key = payload['batch_id'], payload['kpi']
        stat = statistical_summary(kpis, key, unit_metadata).iloc[0]
        comp = fleet_comparison(kpis, bid, key)
        unit = kpi_unit(key, unit_metadata)
        primary_id = st.session_state.batch_id
        primary_value = kpis.loc[kpis.canonical_batch_id == primary_id, key].iloc[0]
        inspected_value = comp['selected']
        a = float(primary_value) if pd.notna(primary_value) else float('nan')
        b = float(inspected_value) if pd.notna(inspected_value) else float('nan')
        difference = b-a if pd.notna(a) and pd.notna(b) else float('nan')
        difference_pct = 100*difference/abs(a) if pd.notna(difference) and a != 0 else None
        st.markdown(f'**{METRICS[key][0]} · {unit}**')
        st.caption(f'Unit validation: {stat["unit_validation_status"]} · Difference = Inspected − Primary')
        pcol, icol, fcol = st.columns(3)
        pcol.metric(f'Primary {primary_id:03d}', adaptive_display_number(a, precision))
        icol.metric(f'Inspected {bid:03d}', adaptive_display_number(b, precision))
        fcol.metric('Fleet median', adaptive_display_number(comp['median'], precision))
        st.write('Difference:', adaptive_display_number(difference, precision),
                 ' · Difference (%):', adaptive_display_number(difference_pct, precision))
        st.caption(f'Valid fleet batches: {int(stat["n"])} · Differences are descriptive, not quality indicators.')
        with st.expander('Fleet statistics, KPI definition and provenance'):
            st.dataframe(stat.to_frame('Value'), use_container_width=True)
            st.caption(f"Definition: {METRICS[key][2]} of {METRICS[key][1]}")
        if st.button('Inspect this batch', key='kpi_to_batch'):
            set_inspection('batch', explicit=True, batch_id=bid)
            st.rerun()
    elif kind == 'signal_summary':
        bid, variable = payload['batch_id'], payload['signal']
        source = signal_cache(signature, variable)
        summaries = within_batch(source.loc[source.canonical_batch_id == bid], variable)
        st.markdown(f'**{names[variable]} · Batch {bid:03d}**')
        info = metadata.loc[metadata.source_column == variable].iloc[0]
        st.caption('Unit: ' + unit_label(info))
        if not summaries.empty:
            r = summaries.iloc[0]
            st.metric('Sample arithmetic mean', adaptive_display_number(r['mean'], precision))
            st.write('Minimum:', adaptive_display_number(r['minimum'], precision),
                     ' | Maximum:', adaptive_display_number(r['maximum'], precision))
            st.write('Sample SD:', adaptive_display_number(r['sample_sd'], precision),
                     ' | Valid observations:', int(r['valid_count']))
            st.caption(f'Count-based coverage: {r["coverage_pct"]:.1f}% · descriptive, not time-weighted')
        with st.expander('Full statistics and provenance'):
            st.dataframe(summaries, hide_index=True, use_container_width=True)
            st.dataframe(info.to_frame('Value'), use_container_width=True)
    elif kind == 'signal':
        bid, row_id, variable = payload['batch_id'], payload['row_id'], payload['signal']
        st.markdown(f'**{names[variable]}**')
        st.caption(f'Batch {bid:03d} · source row {row_id}' + (' · Primary' if bid == st.session_state.batch_id else ' · Inspected'))
        # Query precise source row for inspection, even when outside the active time window.
        batch_info = batches.loc[batches.canonical_batch_id == bid].iloc[0]
        observed = sample_cache(signature, (bid,), (variable,),
            float(batch_info.elapsed_start_hours), float(batch_info.elapsed_end_hours))
        sample = observed.loc[observed.source_row_id == row_id]
        if sample.empty:
            st.warning('Selected source row is unavailable.')
        else:
            r = sample.iloc[0]
            st.write('Elapsed time (h):', repr(float(r.batch_elapsed_hours)))
            st.write('Recorded value:', repr(float(r[variable])) if pd.notna(r[variable]) else 'N/A')
        info = metadata.loc[metadata.source_column == variable].iloc[0]
        st.caption('Unit: ' + unit_label(info))
        with st.expander('Signal provenance'):
            st.dataframe(info.to_frame('Value'), use_container_width=True)
        if st.button('Inspect signal batch', key='signal_to_batch'):
            set_inspection('batch', explicit=True, batch_id=bid)
            st.rerun()
    elif kind == 'distribution':
        key, bin_index = payload['kpi'], payload['bin_index']
        try:
            low, high, members = histogram_members(kpis, key, bin_index)
        except ValueError:
            st.warning('Selected interval is no longer available.')
            return
        st.markdown(f'**{METRICS[key][0]}**')
        st.write(f'Interval: {low:.8g} – {high:.8g} ({kpi_unit(key, unit_metadata)})')
        st.write(f'Valid batches in interval: **{len(members)}**')
        if not members.empty:
            st.dataframe(members.rename(columns={'canonical_batch_id': 'Batch ID', key: 'KPI value'}),
                         hide_index=True, use_container_width=True)
            chosen = st.selectbox('Inspect batch', members.canonical_batch_id.astype(int).tolist(),
                                  key='interval_batch')
            if st.button('Inspect batch', key='interval_to_batch'):
                set_inspection('batch', explicit=True, batch_id=int(chosen))
                st.rerun()


# Native Streamlit tab list with restrained sticky behavior. Verify browser placement on Windows.
st.markdown("""<style>
.stTabs [data-baseweb="tab-list"] {position: sticky; top: 2.75rem; z-index: 20;
  background: var(--background-color, #fff); padding: .3rem 0; border-bottom: 1px solid var(--secondary-background-color, #ddd);}
.stTabs [data-baseweb="tab"] {min-height: 3.6rem; font-size: 1.18rem; font-weight: 650;
  padding-left: 1.35rem; padding-right: 1.35rem;}
.stTabs [data-baseweb="tab"] p {font-size: 1.18rem;}
.stTabs [data-baseweb="tab"][aria-selected="true"] {border-bottom: 3px solid var(--primary-color, currentColor);}
.stTabs [data-baseweb="tab"]:focus-visible {outline: 2px solid currentColor;}
</style>""", unsafe_allow_html=True)

# Reserve side column only when inspector is open; top uses a compact workspace-wide strip.
position = settings['inspector_position']
if position in ('left', 'right') and st.session_state.inspector_open and st.session_state.inspection is not None:
    side_a, side_b = st.columns([1.65, 4.5] if position == 'left' else [4.5, 1.65], gap='medium')
    main_col, inspector_col = (side_b, side_a) if position == 'left' else (side_a, side_b)
else:
    main_col, inspector_col = st.container(), None
if not valid_inspection(st.session_state.inspection, ids, signal_names=metadata.source_column.tolist()):
    st.session_state.inspection = None
# Tab context uses one native tracked selector; apply persistence once per rerun.
active_tab = st.session_state.get('active_analysis_tab')
if active_tab != st.session_state.get('_last_analysis_tab'):
    if st.session_state.get('_last_analysis_tab') is not None:
        item = st.session_state.inspection
        if item and not item.get('pinned'):
            previous_tab = st.session_state._last_analysis_tab
            kind = item['kind']
            compatible = (kind in ('batch', 'kpi') and active_tab in ('🎛️ KPIs', '📊 Analytics')
                          and previous_tab in ('🎛️ KPIs', '📊 Analytics'))
            if not compatible and (not settings['retain_context'] or kind not in ('batch',)):
                st.session_state.inspection = None
    st.session_state._last_analysis_tab = active_tab
if position == 'top' and st.session_state.inspector_open and st.session_state.inspection is not None:
    with st.container(border=True):
        render_inspector(horizontal=True)
with main_col:
    historian_tab, kpis_tab, analytics_tab = st.tabs(['📈 Historian', '🎛️ KPIs', '📊 Analytics'], on_change='rerun', key='active_analysis_tab')
    with historian_tab:
        primary = batches.loc[batches.canonical_batch_id == st.session_state.batch_id].iloc[0]
        last = float(max(batches.loc[batches.canonical_batch_id.isin(selected), 'elapsed_end_hours']))
        start = float(min(batches.loc[batches.canonical_batch_id.isin(selected), 'elapsed_start_hours']))
        max_hour = max(last, start + 0.2)
        with st.container():
            m1, m2, m3, m4 = st.columns(4)
            m1.metric('Current batch', f'{int(primary.canonical_batch_id):03d}')
            m2.metric('Observations', f'{int(primary.observation_count):,}')
            m3.metric('Batch elapsed duration', f'{float(primary.elapsed_end_hours) - float(primary.elapsed_start_hours):.1f} h')
            m4.metric('Compared batches', len(selected))
            with st.expander('Batch metadata / provenance'):
                st.dataframe(batches.loc[batches.canonical_batch_id.isin(selected)].T, use_container_width=True)

        vcol, mcol = st.columns([3, 1])
        with vcol:
            view_mode = st.segmented_control('Chart interaction', ['Inspect', 'Zoom', 'Pan'],
                default='Inspect', key='historian_interaction', help='Inspect enables native point selection. Zoom/Pan control dragging.')
        with mcol:
            chart_layout = st.segmented_control('Chart layout', ['Stacked', 'Compact'],
                default='Stacked', key='historian_layout')
        if view_mode == 'Inspect':
            st.caption('Draw a box to inspect its horizontal time interval. If your browser does not report box edges, use the interval controls below.')
        window = st.slider('Batch elapsed time window (h)', min_value=0.0, max_value=float(max_hour),
                           value=(0.0, float(max_hour)), step=0.2)
        if not selected_vars:
            st.info('Select at least one process variable to view trends.')
        else:
            try:
                validate_selection(ids, selected, selected_vars, signals, *window)
                frame = sample_cache(signature, tuple(selected), tuple(selected_vars), *window)
            except (ValueError, FileNotFoundError) as exc:
                st.error(str(exc))
                st.stop()

            if frame.empty:
                st.warning('No observations in this time window.')
            else:
                for variable in selected_vars:
                    fig = make_chart(frame, variable, selected, metadata)
                    fig.update_layout(height=215 if chart_layout == 'Compact' else 300,
                        dragmode={'Inspect': 'select', 'Zoom': 'zoom', 'Pan': 'pan'}[view_mode],
                        uirevision=f'historian-{variable}-{view_mode}')
                    if view_mode == 'Inspect':
                        # Dense line series need actual marker targets for native point selection.
                        for trace in fig.data:
                            if trace.mode == 'lines':
                                trace.mode = 'lines+markers'
                                trace.marker.size = 4
                                trace.marker.opacity = 0.65
                    event = st.plotly_chart(fig, use_container_width=True,
                            on_select='rerun' if view_mode == 'Inspect' else 'ignore',
                            selection_mode=('points', 'box', 'lasso') if view_mode == 'Inspect' else 'points',
                            key=f'hist_{variable}_{view_mode}',
                            config={'displaylogo': False, 'modeBarButtonsToAdd': ['select2d', 'lasso2d'],
                                    'toImageButtonOptions': {'format': 'png', 'filename': 'indpensim-trend'}})
                    bounds = selection_bounds(event) if view_mode == 'Inspect' else None
                    if bounds is not None:
                        key = f'_interval_{variable}'
                        if st.session_state.get(key) != (bounds, st.session_state.batch_id):
                            st.session_state[key] = (bounds, st.session_state.batch_id)
                            set_inspection('interval', batch_id=st.session_state.batch_id,
                                           signal=variable, start=bounds[0], end=bounds[1])
                with st.expander('Inspect interval · precise time-range fallback'):
                    pick_batch = st.selectbox('Batch', selected, format_func=lambda b: f'Batch {b:03d}', key='hist_interval_batch')
                    pick_signal = st.selectbox('Signal', selected_vars, format_func=lambda v: names[v], key='hist_interval_signal')
                    ta, tb = st.slider('Elapsed-time interval (h)', min_value=0.0,
                                      max_value=float(max_hour), value=tuple(window), step=0.2,
                                      key='hist_interval_range')
                    if st.button('Inspect time interval', type='primary', key='inspect_hist_interval'):
                        set_inspection('interval', explicit=True, batch_id=int(pick_batch),
                                       signal=pick_signal, start=float(ta), end=float(tb))
                        st.rerun()
                if st.button('Reset chart selection / Inspector', key='hist_clear_selection'):
                    for key in list(st.session_state):
                        if key.startswith('_interval_') or key.startswith('hist_') and key.endswith('_Inspect'):
                            del st.session_state[key]
                    if not (st.session_state.inspection or {}).get('pinned'):
                        st.session_state.inspection = None
                        st.session_state.inspector_open = False
                    st.rerun()
                col1, col2 = st.columns([2, 1])
                with col1:
                    st.download_button('Download selected observations (CSV)', data=csv_bytes(frame),
                                       file_name='indpensim-selected-observations.csv', mime='text/csv')
                with col2:
                    st.download_button('Download first trend (HTML)',
                                       data=make_chart(frame, selected_vars[0], selected, metadata).to_html(
                                           full_html=True, include_plotlyjs=True),
                                       file_name='indpensim-trend.html', mime='text/html')
                st.caption(f'{len(frame):,} raw observations · {len(selected)} selected batch(es) · source row IDs retained')
                with st.expander('Fleet trajectory envelope · exact observed times'):
                    st.caption('Descriptive fleet comparison at identical batch-relative elapsed times only. '
                               'No interpolation, resampling, SPC limits or process-quality judgement. '
                               'Fleet excludes the Primary batch.')
                    env_signal = st.selectbox('Envelope signal', selected_vars,
                        format_func=lambda v: names[v], key='v08_envelope_signal')
                    bands = st.multiselect('Percentile bands', ['10–90', '25–75'],
                        default=['10–90'], key='v08_envelope_bands')
                    signal_data = signal_cache(signature, env_signal)
                    env = exact_time_envelope(signal_data, env_signal,
                                              excluded_batch=st.session_state.batch_id)
                    selected_primary = signal_data.loc[
                        signal_data.canonical_batch_id == st.session_state.batch_id].sort_values('source_row_id')
                    fig_env = go.Figure()
                    for band, lo, hi, fill in [('10–90', 'p10', 'p90', 'rgba(100,116,139,0.12)'),
                                                ('25–75', 'p25', 'p75', 'rgba(100,116,139,0.24)')]:
                        if band in bands and not env.empty:
                            fig_env.add_trace(go.Scatter(x=env.batch_elapsed_hours, y=env[lo],
                                line=dict(width=0), hoverinfo='skip', showlegend=False, name=lo))
                            fig_env.add_trace(go.Scatter(x=env.batch_elapsed_hours, y=env[hi],
                                fill='tonexty', fillcolor=fill, line=dict(width=0),
                                name=f'{band} percentile band', hoverinfo='skip'))
                    if not env.empty:
                        fig_env.add_trace(go.Scatter(x=env.batch_elapsed_hours, y=env['median'],
                            mode='lines', name='Other-batch median', line=dict(color='#64748b', width=2),
                            customdata=env[['batch_count']].to_numpy(),
                            hovertemplate='Elapsed: %{x:.17g} h<br>Median: %{y:.17g}'
                                          '<br>Contributing batches: %{customdata[0]}<extra></extra>'))
                    fig_env.add_trace(go.Scatter(x=selected_primary.batch_elapsed_hours,
                        y=selected_primary[env_signal], mode='lines', connectgaps=False,
                        name=f'Primary {st.session_state.batch_id:03d}',
                        line=dict(color='#2563eb', width=3)))
                    signal_unit = unit_label(metadata.loc[metadata.source_column == env_signal].iloc[0])
                    fig_env.update_layout(xaxis_title='Batch elapsed time (h)', yaxis_title=signal_unit,
                        height=340, margin=dict(l=12, r=12, t=25, b=12),
                        legend=dict(orientation='h', y=1.14))
                    st.plotly_chart(fig_env, use_container_width=True, key='v08_envelope_plot')
                    if env.empty:
                        st.info('No finite matching fleet observations available.')
                    else:
                        st.caption(f'{len(env)} observed time coordinates · contributing batch count varies by time '
                                   f'(min {int(env.batch_count.min())}, max {int(env.batch_count.max())}). '
                                   f'Signal unit: {signal_unit}.')
                        st.download_button('Download exact-time envelope (CSV)', variability_csv(env.assign(
                            signal=env_signal, unit_status=signal_unit, primary_excluded=st.session_state.batch_id)),
                            file_name='indpensim-v08-trajectory-envelope.csv', mime='text/csv')


    with kpis_tab:
        try:
            kpis, coverage = analytics_cache(signature)
            if len(kpis) != len(ids) or set(kpis.canonical_batch_id) != set(ids):
                raise ValueError('Analytics batch count / ID mismatch')
        except Exception as exc:
            st.error(f'Unable to compute batch analytics: {exc}')
        else:
            current = kpis.loc[kpis.canonical_batch_id == st.session_state.batch_id].iloc[0]
            unit_metadata = metadata_cache(signature)
            st.subheader(f'Batch {int(st.session_state.batch_id):03d} · Performance KPIs')
            highlighted = ['duration_hours', 'peak_penicillin', 'final_volume', 'yield_total']
            cards = st.columns(4)
            for card, key in zip(cards, highlighted):
                unit = kpi_unit(key, unit_metadata)
                display_unit = '' if unit in ('pH', 'Unit unverified') else f' {unit}'
                card.metric(METRICS[key][0], f'{format_number(current[key], key)}{display_unit}')
                if unit == 'Unit unverified':
                    card.caption('Source-reported · unit unverified' if key == 'yield_total' else 'Unit unverified')
            st.caption('Batch-level descriptive statistics · source-reported yield units unverified · no quality judgement.')

            default_kpis = ['peak_penicillin', 'mean_ph', 'final_volume', 'yield_total']
            picks = st.multiselect('Comparison KPIs (up to 4)', list(METRICS),
                                   default=default_kpis, max_selections=4, key='analytics_kpis',
                                   format_func=lambda key: kpi_label(key, unit_metadata))
            if not picks:
                st.info('Select at least one KPI to compare batches.')
            else:
                for start_idx in range(0, len(picks), 2):
                    chart_columns = st.columns(2)
                    for column, pick in zip(chart_columns, picks[start_idx:start_idx + 2]):
                        cmp = fleet_comparison(kpis, st.session_state.batch_id, pick)
                        unit = kpi_unit(pick, unit_metadata)
                        fig = scatter_chart(kpis, pick, st.session_state.batch_id, comparison, unit, settings,
                                            inspected=(st.session_state.inspection or {}).get('payload', {}).get('batch_id'))
                        with column:
                            st.markdown(f'**{METRICS[pick][0]}**')
                            event = st.plotly_chart(fig, use_container_width=True,
                                                    config={'displaylogo': False}, on_select='rerun',
                                                    selection_mode='points', key=f'scatter_{pick}')
                            bid = selected_scatter_batch(event, fig)
                            last_key = f'_selected_scatter_{pick}'
                            if bid != st.session_state.get(last_key):
                                st.session_state[last_key] = bid
                                if bid in ids:
                                    set_inspection('kpi', batch_id=bid, kpi=pick)
                                    st.rerun()
                            pct = f"{cmp['percent_delta']:+.2f}%" if cmp['percent_delta'] is not None else 'N/A'
                            st.caption(f"Selected: {display_number(cmp['selected'], settings['precision'])} · "
                                       f"Fleet median: {display_number(cmp['median'], settings['precision'])} · "
                                       f"Difference: {pct}")
                            if unit == 'Unit unverified':
                                st.caption('Unit unverified')
            if st.button('Clear KPI inspection', key='kpi_clear_inspection'):
                if st.session_state.inspection and not st.session_state.inspection.get('pinned'):
                    st.session_state.inspection = None
                    st.session_state.inspector_open = False
                for key in list(st.session_state):
                    if key.startswith('scatter_') or key.startswith('_selected_scatter_'):
                        del st.session_state[key]
                st.rerun()
            with st.expander('Inspect a batch KPI (selection fallback)'):
                pick_batch = st.selectbox('Batch ID to inspect', ids,
                                          format_func=lambda v: f'Batch {v:03d}', key='inspect_batch_select')
                pick_kpi = st.selectbox('KPI to inspect', list(METRICS),
                                        format_func=lambda k: METRICS[k][0], key='inspect_kpi_select')
                if st.button('Inspect selected KPI'):
                    set_inspection('kpi', explicit=True, batch_id=pick_batch, kpi=pick_kpi)
            with st.expander('Full fleet KPI table and provenance', expanded=False):
                st.subheader('Batch KPI comparison')
                sort_col, sort_dir = st.columns([3, 1])
                with sort_col:
                    sort_key = st.selectbox('Sort by KPI', list(METRICS),
                                            format_func=lambda key: METRICS[key][0],
                                            index=list(METRICS).index('peak_penicillin'))
                with sort_dir:
                    ascending = st.selectbox('Order', ['Descending', 'Ascending']) == 'Ascending'
                view = formatted_table(kpis, unit_metadata, st.session_state.batch_id,
                                       comparison, sort_key, ascending)
                st.dataframe(view.style.apply(highlight_rows, axis=1), hide_index=True,
                             use_container_width=True)
                st.caption('▶ Primary batch (blue) · ● Additional selected batches (green). '
                           'Rows retain their highlight when sorted. Table values are display-rounded only.')
                st.download_button('Download batch KPIs (CSV)', export_csv(kpis),
                                   file_name='indpensim-v06-batch-kpis.csv', mime='text/csv')
                with st.expander('KPI definitions, coverage, and provenance'):
                    st.caption('Coverage = finite recorded observations / source rows. No interpolation. '
                               'Offline samples are sparse. Source statistics report availability, not time-series coverage.')
                    detail = coverage.loc[coverage.canonical_batch_id == st.session_state.batch_id].copy()
                    detail['definition'] = detail.kpi.map({key: f'{label} ({kind})' for key, (label, col, kind) in METRICS.items()})
                    st.dataframe(detail, hide_index=True, use_container_width=True)
                    st.caption('All yield and harvest statistics are original source-reported values with unverified units.')
    with analytics_tab:
        try:
            kpis, coverage = analytics_cache(signature)
            unit_metadata = metadata_cache(signature)
            if len(kpis) != len(ids) or set(kpis.canonical_batch_id) != set(ids):
                raise ValueError('Analytics batch count / ID mismatch')
        except Exception as exc:
            st.error(f'Unable to compute batch analytics: {exc}')
        else:
            restore_view_state('v081_analysis_view')
            analysis_view = st.segmented_control(
                'Analysis workspace',
                ['Batch Comparison', 'Batch Ranking', 'Relationships', 'Process Phases', 'Variability', 'Multivariate Analysis'],
                default='Batch Comparison', key='v081_analysis_view',
                selection_mode='single', width='stretch')
            save_view_state('v081_analysis_view')
            if analysis_view is None:
                analysis_view = 'Batch Comparison'
            st.caption(f'Primary: Batch {st.session_state.batch_id:03d} · '
                       f'Overlays: {len(comparison)} · Select one analysis to reduce scrolling.')
            inspected_id = (st.session_state.inspection or {}).get('payload', {}).get('batch_id')
            if analysis_view == 'Multivariate Analysis':
                render_multivariate(kpis, unit_metadata, st.session_state.batch_id, inspected_id, ids,
                    lambda cols: multivariate_signal_cache(signature, cols), set_inspection)
            elif analysis_view == 'Batch Comparison':
                st.subheader('Batch Comparison · 2–6 batches')
                inspected_id = (st.session_state.inspection or {}).get('payload', {}).get('batch_id')
                default_compare = list(dict.fromkeys([st.session_state.batch_id, *comparison]))[:6]
                if len(default_compare) < 2:
                    default_compare.append(next(v for v in ids if v != st.session_state.batch_id))
                if 'v07_compare_batches' not in st.session_state:
                    st.session_state.v07_compare_batches = default_compare
                restore_view_state('v07_compare_batches')
                compare_ids = st.multiselect('Batches to compare', ids, max_selections=6,
                                             key='v07_compare_batches', format_func=lambda b: f'Batch {b:03d}')
                restore_view_state('v07_compare_metrics')
                compare_metrics = st.multiselect('Comparison table KPIs', list(METRICS),
                                                 default=['peak_penicillin', 'yield_total'],
                                                 key='v07_compare_metrics',
                                                 format_func=lambda k: kpi_label(k, unit_metadata))
                if len(compare_ids) < 2 or not compare_metrics:
                    st.info('Choose at least two batches and one KPI.')
                else:
                    compare_frame = comparison_table(kpis, coverage, compare_ids, compare_metrics,
                                                     unit_metadata, st.session_state.batch_id, inspected_id)
                    essential = ['Batch ID', 'Role', 'KPI label', 'Value', 'Unit',
                                 'Fleet median', 'Difference', 'Difference (%)']
                    st.dataframe(compare_frame[essential].rename(columns={'Batch ID': 'Batch',
                        'KPI label': 'KPI'}), hide_index=True, use_container_width=True)
                    with st.expander('Technical comparison detail · full precision'):
                        st.dataframe(compare_frame, hide_index=True, use_container_width=True)
                    st.caption('Fleet median uses all finite batches. Differences indicate magnitude, not quality. '
                               'Undefined percentage differences shown as blank. Unit status follows source metadata.')
                    st.download_button('Download comparison (CSV)', full_precision_csv(compare_frame),
                                       file_name='indpensim-v07-comparison.csv', mime='text/csv')

            elif analysis_view == 'Batch Ranking':
                st.subheader('Batch ranking')
                rank_col, order_col = st.columns([3, 1])
                with rank_col:
                    rank_metric = st.selectbox('Ranking KPI', list(METRICS),
                                               format_func=lambda k: kpi_label(k, unit_metadata))
                with order_col:
                    rank_ascending = st.selectbox('Ranking order', ['Descending', 'Ascending']) == 'Ascending'
                ranked = rank_batches(kpis, coverage, rank_metric, unit_metadata,
                                      st.session_state.batch_id, inspected_id, rank_ascending)
                rank_valid = ranked.dropna(subset=['KPI value']).head(20).iloc[::-1]
                if not rank_valid.empty:
                    colors = ['#2563eb' if role.startswith('Primary') else
                              '#e69f00' if role == 'Inspected' else '#64748b'
                              for role in rank_valid['Role']]
                    rank_fig = go.Figure(go.Bar(x=rank_valid['KPI value'],
                        y=[f'Batch {int(v):03d}' for v in rank_valid['Batch ID']],
                        orientation='h', marker_color=colors,
                        hovertemplate='%{y}: %{x:.17g}<extra></extra>'))
                    rank_fig.update_layout(height=440, margin=dict(l=10, r=10, t=10, b=20),
                        xaxis_title=f'{METRICS[rank_metric][0]} · {kpi_unit(rank_metric, unit_metadata)}',
                        yaxis_title='Numerical order · top 20 available')
                    st.plotly_chart(rank_fig, use_container_width=True, key='v083_rank_chart')
                with st.expander('Full ranking table · full precision'):
                    st.dataframe(ranked, hide_index=True, use_container_width=True)
                st.caption('Descriptive order only; missing values last. Batch IDs are not timestamps.')
                st.download_button('Download ranking (CSV)', full_precision_csv(ranked),
                                   file_name='indpensim-v07-ranking.csv', mime='text/csv')

            elif analysis_view == 'Relationships':
                restore_view_state('v081_relationship_view')
                relationship_view = st.segmented_control(
                    'Relationship view', ['Distributions', 'KPI to KPI', 'Process to KPI'],
                    default='Distributions', key='v081_relationship_view', width='stretch')
                save_view_state('v081_relationship_view')
                if relationship_view in (None, 'Distributions'):
                    st.subheader('KPI distributions')
                    distribution_key = st.selectbox('Distribution KPI', list(METRICS),
                                                   format_func=lambda key: kpi_label(key, unit_metadata),
                                                   index=list(METRICS).index('peak_penicillin'))
                    unit = kpi_unit(distribution_key, unit_metadata)
                    summary = statistical_summary(kpis, distribution_key, unit_metadata)
                    sample_size = int(summary.iloc[0]['n'])
                    if sample_size == 0:
                        st.info('No valid batch observations for this KPI. Statistics unavailable.')
                    else:
                        left, right = st.columns(2)
                        with left:
                            st.markdown('**Histogram**')
                            st.plotly_chart(histogram_chart(kpis, distribution_key, unit), use_container_width=True,
                                            config={'displaylogo': False})
                        with right:
                            st.markdown('**Box plot**')
                            st.plotly_chart(box_chart(kpis, distribution_key, unit), use_container_width=True,
                                            config={'displaylogo': False})
                    counts, edges = histogram_counts(kpis, distribution_key)
                    if len(counts):
                        with st.expander('Inspect histogram interval'):
                            bin_index = st.selectbox('Interval', list(range(len(counts))),
                                format_func=lambda i: f'{edges[i]:.4g} – {edges[i+1]:.4g} ({counts[i]} batches)',
                                key=f'bin_{distribution_key}')
                            if st.button('Inspect interval'):
                                set_inspection('distribution', explicit=True, kpi=distribution_key, bin_index=int(bin_index))
                    stat_row = summary.iloc[0]
                    with st.expander('Statistical summary', expanded=False):
                        stat_names = [('n', 'Valid batches'), ('mean', 'Mean'), ('median', 'Median'),
                                      ('sd', 'Sample SD'), ('p5', 'P5'), ('p25', 'P25'),
                                      ('p75', 'P75'), ('p95', 'P95'), ('iqr', 'IQR'), ('cv_pct', 'CV (%)')]
                        display_stats = pd.DataFrame([
                            {'Statistic': label, 'Value': str(int(stat_row[key])) if key == 'n' else
                             display_number(stat_row[key], settings['precision'])}
                            for key, label in stat_names])
                        st.dataframe(display_stats, hide_index=True, use_container_width=True)
                        st.caption(f"{stat_row['kpi_label']} · {stat_row['unit']} · "
                                   f"Unit validation: {stat_row['unit_validation_status']}")
                    if unit == 'Unit unverified':
                        st.caption('Unit unverified')
                    st.caption('One finite KPI value per batch; no imputation. Distribution is exploratory, not SPC. '
                               'Batch IDs do not establish chronological order.')
                    st.download_button('Download statistical summary (CSV)', summary_csv(summary),
                                       file_name='indpensim-v06-statistical-summary.csv', mime='text/csv')
                if relationship_view == 'KPI to KPI':
                    st.subheader('KPI relationships')
                    axis_x, axis_y = st.columns(2)
                    with axis_x:
                        relationship_x = st.selectbox('X-axis KPI', list(METRICS), index=list(METRICS).index('peak_penicillin'),
                                                      format_func=lambda key: kpi_label(key, unit_metadata))
                    with axis_y:
                        relationship_y = st.selectbox('Y-axis KPI', list(METRICS), index=list(METRICS).index('yield_total'),
                                                      format_func=lambda key: kpi_label(key, unit_metadata))
                    pairs = paired_observations(kpis, relationship_x, relationship_y)
                    correlation = correlation_statistics(pairs, relationship_x, relationship_y)
                    stat1, stat2, stat3 = st.columns(3)
                    stat1.metric('Valid paired batches (n)', correlation['n'])
                    stat2.metric('Pearson r', display_number(correlation['pearson'], settings['precision']))
                    stat3.metric('Spearman ρ', display_number(correlation['spearman'], settings['precision']))
                    if relationship_x == relationship_y:
                        st.info('Same KPI on both axes. This is a self-comparison, not an independent relationship.')
                    if correlation['pearson'] is None or correlation['spearman'] is None:
                        st.info('Correlation undefined: fewer than two valid pairs or a constant variable.')
                    inspected = st.session_state.inspection
                    inspected_id = (inspected.get('payload', {}).get('batch_id') if inspected else None)
                    if pairs.empty:
                        st.info('No finite, pairwise-complete batch observations for this KPI pair.')
                    else:
                        relationship_fig = relationship_chart(pairs, relationship_x, relationship_y, unit_metadata,
                                            st.session_state.batch_id, inspected_id, comparison, settings)
                        relationship_event = st.plotly_chart(relationship_fig, use_container_width=True,
                                            config={'displaylogo': False}, on_select='rerun',
                                            selection_mode='points', key='relationship_scatter')
                        relationship_batch = selected_scatter_batch(relationship_event, relationship_fig)
                        last_selection = '_selected_relationship'
                        if relationship_batch != st.session_state.get(last_selection):
                            st.session_state[last_selection] = relationship_batch
                            if relationship_batch in ids:
                                set_inspection('kpi', batch_id=relationship_batch, kpi=relationship_y)
                        with st.expander('Inspect a relationship point (selection fallback)'):
                            selected_id = st.selectbox('Valid paired batch', pairs.canonical_batch_id.astype(int).tolist(),
                                                       key='relationship_batch_fallback')
                            if st.button('Inspect relationship batch'):
                                set_inspection('kpi', explicit=True, batch_id=int(selected_id), kpi=relationship_y)
                    st.caption('Exploratory association only, not causation. Pairwise-complete finite observations; '
                               'no imputation. Batch IDs are identities, not chronological order.')
                    st.download_button('Download paired KPI observations (CSV)',
                                       paired_export(pairs, relationship_x, relationship_y, unit_metadata),
                                       file_name='indpensim-v06-kpi-relationships.csv', mime='text/csv')

                if relationship_view == 'Process to KPI':
                    st.subheader('Process-to-KPI Relationships')
                    st.caption('Exploratory association; no causation, interpolation, imputation, or time weighting.')
                    proc_a, proc_b, proc_c = st.columns([2, 1, 2])
                    with proc_a:
                        restore_view_state('v07_process_signal')
                        process_var = st.selectbox('Process signal', signals,
                                                   format_func=lambda v: names[v], key='v07_process_signal')
                    with proc_b:
                        restore_view_state('v07_signal_method')
                        method = st.selectbox('Summary', ['mean', 'min', 'max', 'final'],
                                              key='v07_signal_method')
                    with proc_c:
                        restore_view_state('v07_process_kpi')
                        process_metric = st.selectbox('Related KPI', list(METRICS),
                                                      format_func=lambda k: kpi_label(k, unit_metadata),
                                                      key='v07_process_kpi')
                    source_signal = signal_cache(signature, process_var)
                    summaries = signal_summaries(source_signal, process_var, method)
                    process_pairs = process_kpi_pairs(summaries, kpis, process_metric)
                    process_stats = correlation_statistics(process_pairs, 'signal_summary', process_metric)
                    p1, p2, p3 = st.columns(3)
                    p1.metric('Valid paired batches (n)', process_stats['n'])
                    p2.metric('Pearson r', display_number(process_stats['pearson'], settings['precision']))
                    p3.metric('Spearman ρ', display_number(process_stats['spearman'], settings['precision']))
                    if process_stats['pearson'] is None or process_stats['spearman'] is None:
                        st.info('Correlation undefined: insufficient pairs or constant variable.')
                    if process_pairs.empty:
                        st.info('No finite signal/KPI pairs for the selected variables.')
                    else:
                        signal_info = metadata.loc[metadata.source_column == process_var].iloc[0]
                        process_fig = go.Figure()
                        for role, mask, color, symbol in [
                            ('Fleet', ~process_pairs.canonical_batch_id.isin([st.session_state.batch_id, inspected_id]), '#64748b', 'circle'),
                            ('Primary', process_pairs.canonical_batch_id.eq(st.session_state.batch_id) &
                             process_pairs.canonical_batch_id.ne(inspected_id), '#2563eb', 'star'),
                            ('Inspected', process_pairs.canonical_batch_id.eq(inspected_id), '#e69f00', 'x')]:
                            subset = process_pairs.loc[mask]
                            if subset.empty:
                                continue
                            process_fig.add_trace(go.Scatter(
                                x=subset.signal_summary, y=subset[process_metric], mode='markers', name=role,
                                customdata=[[int(b), int(n), float(c)] for b, n, c in zip(
                                    subset.canonical_batch_id, subset.valid_count, subset.coverage_pct)],
                                marker={'size': 13, 'color': color, 'symbol': symbol},
                                hovertemplate='Batch %{customdata[0]}<br>Valid signal samples: %{customdata[1]}'
                                              '<br>Coverage: %{customdata[2]:.2f}%<br>Signal: %{x:.17g}'
                                              '<br>KPI: %{y:.17g}<extra>%{fullData.name}</extra>'))
                        process_fig.update_layout(
                            xaxis_title=f'{names[process_var]} · {method} ({unit_label(signal_info)})',
                            yaxis_title=f'{METRICS[process_metric][0]} ({kpi_unit(process_metric, unit_metadata)})',
                            height=340 if settings['chart_density'] == 'compact' else 420,
                            margin=dict(l=15, r=15, t=20, b=15), legend=dict(orientation='h', y=1.12))
                        process_event = st.plotly_chart(process_fig, use_container_width=True,
                            config={'displaylogo': False}, on_select='rerun', selection_mode='points', key='v07_process_scatter')
                        selected_process_batch = selected_scatter_batch(process_event, process_fig)
                        if selected_process_batch != st.session_state.get('_v07_last_process_point'):
                            st.session_state._v07_last_process_point = selected_process_batch
                            if selected_process_batch in set(process_pairs.canonical_batch_id):
                                set_inspection('kpi', batch_id=int(selected_process_batch), kpi=process_metric)
                        with st.expander('Inspect process relationship point (fallback)'):
                            fallback_id = st.selectbox('Paired batch ID', process_pairs.canonical_batch_id.astype(int).tolist(),
                                                       key='v07_process_fallback')
                            if st.button('Inspect paired batch', key='v07_inspect_paired'):
                                set_inspection('kpi', explicit=True, batch_id=int(fallback_id), kpi=process_metric)
                    st.caption(f'Signal unit: {unit_label(metadata.loc[metadata.source_column == process_var].iloc[0])}. '
                               'Final = last finite value in source elapsed-time order; coverage = finite samples / source rows.')
                    st.download_button('Download process/KPI pairs (CSV)',
                        diagnostics_export(process_pairs, process_var, method, process_metric, unit_metadata),
                        file_name='indpensim-v07-process-kpi.csv', mime='text/csv')


            elif analysis_view == 'Process Phases':
                st.subheader('Process phases · exploratory relative time')
                st.caption('Early / Middle / Late are user-defined fractions of each batch’s observed elapsed duration, '
                           'NOT biological or operational phases. Arithmetic sample means; no interpolation or time weighting.')
                phase_a, phase_b, phase_c = st.columns([2, 1, 1])
                with phase_a:
                    restore_view_state('v08_phase_signal')
                    phase_signal = st.selectbox('Phase signal', signals, format_func=lambda v: names[v],
                                                key='v08_phase_signal')
                with phase_b:
                    early_end = st.number_input('Early ends (%)', min_value=1.0, max_value=98.0,
                                                value=100 / 3, step=1.0, format='%.2f', key='v081_early_pct') / 100
                with phase_c:
                    late_start = st.number_input('Late begins (%)', min_value=2.0, max_value=99.0,
                                                value=200 / 3, step=1.0, format='%.2f', key='v081_late_pct') / 100
                if early_end >= late_start:
                    st.warning('Early boundary must be smaller than Late boundary.')
                else:
                    phase_source = signal_cache(signature, phase_signal)
                    phase_table = phase_summaries(phase_source, phase_signal,
                                                   (early_end, late_start))
                    phase_table = phase_table.assign(signal=phase_signal,
                        unit_status=unit_label(metadata.loc[metadata.source_column == phase_signal].iloc[0]))
                    phase_visible = phase_table.loc[phase_table.canonical_batch_id.isin(selected)].copy()
                    with st.expander('Full phase statistics · counts, coverage, provenance'):
                        st.dataframe(phase_visible, hide_index=True, use_container_width=True)
                    if not phase_visible.empty:
                        phase_fig = go.Figure()
                        inspected = st.session_state.inspection
                        inspect_id = inspected.get('payload', {}).get('batch_id') if inspected else None
                        for batch_id in phase_visible.canonical_batch_id.unique():
                            part = phase_visible.loc[phase_visible.canonical_batch_id == batch_id]
                            color = ('#E69F00' if batch_id == inspect_id and batch_id != st.session_state.batch_id
                                     else '#2563EB' if batch_id == st.session_state.batch_id else '#64748B')
                            role = ('Inspected' if batch_id == inspect_id and batch_id != st.session_state.batch_id
                                    else 'Primary' if batch_id == st.session_state.batch_id else 'Overlay')
                            phase_fig.add_trace(go.Bar(
                                x=part['phase'], y=part['mean'], name=f'Batch {int(batch_id):03d} · {role}',
                                marker=dict(color=[{'Early': '#4c9aaf', 'Middle': '#9b83b9',
                                                    'Late': '#bb9b58'}.get(str(v), '#64748b') for v in part['phase']],
                                    line=dict(color=color, width=3 if role != 'Overlay' else 1),
                                    pattern=dict(shape=['/' if role == 'Primary' else
                                                        'x' if role == 'Inspected' else '' for _ in part['phase']])),
                                customdata=part[['valid_count', 'coverage_pct']].to_numpy(),
                                hovertemplate='Phase %{x}<br>Mean: %{y:.17g}<br>Valid: %{customdata[0]}'
                                              '<br>Coverage: %{customdata[1]:.2f}%<extra>%{fullData.name}</extra>'))
                        phase_fig.update_layout(barmode='group', height=320,
                            xaxis_title='User-defined relative-time phase',
                            yaxis_title=unit_label(metadata.loc[metadata.source_column == phase_signal].iloc[0]),
                            margin=dict(l=10, r=10, t=15, b=15), legend=dict(orientation='h', y=1.12))
                        st.plotly_chart(phase_fig, use_container_width=True, key='v08_phases_chart')
                    st.download_button('Download full-fleet phases (CSV)', variability_csv(phase_table),
                        file_name='indpensim-v08-phases.csv', mime='text/csv')

            elif analysis_view == 'Variability':
                st.subheader('Process variability · descriptive')
                st.caption('Within-batch measurements are serial observations, NOT independent replicates. '
                           'Between-batch statistics use one summary per batch. CV undefined at zero mean; '
                           'sample SD undefined when n < 2. No capability or control inference.')
                restore_view_state('v08_variability_signal')
                variability_signal = st.selectbox('Variability signal', signals,
                                format_func=lambda v: names[v], key='v08_variability_signal')
                variability_source = signal_cache(signature, variability_signal)
                within_table = within_batch(variability_source, variability_signal)
                between = between_batch(within_table)
                unit_status = unit_label(metadata.loc[metadata.source_column == variability_signal].iloc[0])
                within_table = within_table.assign(signal=variability_signal, unit_status=unit_status)
                st.caption(f'Signal unit: {unit_status} · between-batch distribution of sample arithmetic means')
                c1, c2, c3, c4 = st.columns(4)
                c1.metric('Valid batches', between['valid_batch_count'])
                c2.metric('Fleet median of means', adaptive_display_number(between['median'], settings['precision']))
                c3.metric('IQR of means', adaptive_display_number(between['iqr'], settings['precision']))
                c4.metric('Sample SD of means', adaptive_display_number(between['sample_sd'], settings['precision']))
                with st.expander('Within-batch statistics · full precision and provenance'):
                    st.dataframe(within_table.loc[within_table.canonical_batch_id.isin(selected)],
                                 hide_index=True, use_container_width=True)
                var_fig = go.Figure()
                for role, mask, color in [
                    ('Other', ~within_table.canonical_batch_id.isin([st.session_state.batch_id,
                        st.session_state.inspection.get('payload', {}).get('batch_id')
                        if st.session_state.inspection else None]), '#64748b'),
                    ('Primary', within_table.canonical_batch_id.eq(st.session_state.batch_id), '#2563eb'),
                    ('Inspected', within_table.canonical_batch_id.eq(
                        st.session_state.inspection.get('payload', {}).get('batch_id')
                        if st.session_state.inspection else None) &
                        within_table.canonical_batch_id.ne(st.session_state.batch_id), '#e69f00')]:
                    part = within_table.loc[mask]
                    if not part.empty:
                        var_fig.add_trace(go.Scatter(x=part.canonical_batch_id, y=part['mean'],
                            mode='markers', name=role, marker=dict(color=color, size=10 if role != 'Other' else 6),
                            customdata=part[['valid_count', 'sample_sd', 'cv_pct']].to_numpy(),
                            hovertemplate='Batch %{x}<br>Mean %{y:.17g}<br>Valid %{customdata[0]}'
                                          '<br>Sample SD %{customdata[1]:.17g}'
                                          '<br>CV %{customdata[2]:.17g}%<extra></extra>'))
                if pd.notna(between['median']):
                    var_fig.add_hline(y=float(between['median']), line_color='#0D9488',
                                      line_dash='dash', annotation_text='Fleet median · descriptive',
                                      annotation_position='top left')
                var_fig.update_layout(height=320, xaxis_title='Canonical batch ID (not chronology)',
                    yaxis_title=f'Batch sample mean · {unit_status}', margin=dict(l=10, r=10, t=15, b=15))
                var_view = st.segmented_control('Visualization', ['Fleet Scatter', 'Distribution'],
                    default='Fleet Scatter', key='v083_variability_view')
                if var_view == 'Distribution':
                    distribution = pd.to_numeric(within_table['mean'], errors='coerce').dropna()
                    dist_fig = go.Figure(go.Box(x=distribution, name='Batch arithmetic means',
                                               orientation='h', boxpoints='all', jitter=0.25,
                                               marker_color='#64748b'))
                    dist_fig.update_layout(height=270, margin=dict(l=10,r=10,t=10,b=15),
                        xaxis_title=f'Distribution of batch sample means · {unit_status}')
                    st.plotly_chart(dist_fig, use_container_width=True, key='v083_variability_distribution')
                else:
                    st.plotly_chart(var_fig, use_container_width=True, key='v08_variability_chart')
                export_a, export_b = st.columns(2)
                with export_a:
                    st.download_button('Within-batch CSV', variability_csv(within_table),
                        file_name='indpensim-v08-within-variability.csv', mime='text/csv')
                with export_b:
                    st.download_button('Between-batch CSV',
                        variability_csv(pd.DataFrame([{**between, 'signal': variability_signal,
                                                       'unit_status': unit_status, 'summary': 'batch_arithmetic_mean'}])),
                        file_name='indpensim-v08-between-variability.csv', mime='text/csv')

            # Preserve active analysis-specific controls between workspace switches.
            for state_key in ('v07_compare_batches', 'v07_compare_metrics', 'v07_process_signal',
                              'v07_signal_method', 'v07_process_kpi', 'v08_phase_signal',
                              'v08_variability_signal'):
                if state_key in st.session_state:
                    save_view_state(state_key)


if position in ('left', 'right') and inspector_col is not None:
    with inspector_col:
        render_inspector()
