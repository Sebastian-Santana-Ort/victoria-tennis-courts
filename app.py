# app.py
# Main Streamlit application — Supabase version
# Run with:  streamlit run app.py

import streamlit as st
import folium
from streamlit_folium import st_folium

from courts import get_courts
from db import add_report, get_all_latest_reports, pretty_time_ago


# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Victoria Tennis Courts",
    page_icon="🎾",
    layout="centered",
)


# ── Load courts from Supabase ─────────────────────────────────────────────────
# Cached for 1 hour so we don't query Supabase on every page interaction.
# If you add a new court in Supabase, it will appear here within an hour,
# or immediately if you restart the app.
@st.cache_data(ttl=3600)
def load_courts():
    return get_courts()

COURTS = load_courts()


# ── Helper: availability colour ───────────────────────────────────────────────
def availability_color(open_courts, total_courts):
    if open_courts == 0:
        return "red"
    ratio = open_courts / total_courts
    if ratio <= 0.4:
        return "orange"
    return "green"


# ── Build the Folium map ──────────────────────────────────────────────────────
def build_map(reports):
    m = folium.Map(location=[48.4405, -123.3500], zoom_start=12, tiles="OpenStreetMap")

    for court in COURTS:
        report = reports.get(court["id"])

        if report:
            open_n     = report["open_courts"]
            label      = f"{open_n}/{court['total_courts']} open"
            color      = availability_color(open_n, court["total_courts"])
            time_str   = pretty_time_ago(report["reported_at"])
            popup_text = f"<b>{court['name']}</b><br>{label}<br><i>Updated {time_str}</i>"
        else:
            color      = "gray"
            label      = "No report yet"
            popup_text = f"<b>{court['name']}</b><br>No recent reports"

        folium.Marker(
            location=[court["lat"], court["lng"]],
            popup=folium.Popup(popup_text, max_width=200),
            tooltip=f"{court['name']} — {label}",
            icon=folium.Icon(color=color, icon="circle", prefix="fa"),
        ).add_to(m)

    return m


# ── Fetch latest reports for all courts ──────────────────────────────────────
court_ids = [c["id"] for c in COURTS]
reports   = get_all_latest_reports(court_ids)


# ── Header ────────────────────────────────────────────────────────────────────
st.title("🎾 Victoria Tennis Courts")
st.caption("Community-reported court availability · Reports expire after 2 hours")


# ── Map ───────────────────────────────────────────────────────────────────────
st.subheader("Map")
m = build_map(reports)
st_folium(m, width=700, height=350, returned_objects=[])


# ── Legend ────────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.markdown("🟢 **Available**")
col2.markdown("🟠 **Limited**")
col3.markdown("🔴 **Full**")
col4.markdown("⚫ **No report**")

st.divider()


# ── Court list ────────────────────────────────────────────────────────────────
st.subheader("Court Status")

for court in COURTS:
    report = reports.get(court["id"])

    with st.container(border=True):
        left, right = st.columns([3, 1])

        with left:
            st.markdown(f"**{court['name']}**")

        with right:
            if report:
                open_n = report["open_courts"]
                color  = availability_color(open_n, court["total_courts"])
                emoji  = {"green": "🟢", "orange": "🟠", "red": "🔴"}.get(color, "⚫")
                st.markdown(f"{emoji} **{open_n}/{court['total_courts']}**")
                st.caption(pretty_time_ago(report["reported_at"]))
            else:
                st.markdown("⚫ **—**")
                st.caption("No recent report")

        if report:
            progress = report["open_courts"] / court["total_courts"]
            st.progress(progress)

st.divider()


# ── Report form ───────────────────────────────────────────────────────────────
st.subheader("📣 Report Court Availability")
st.write("Just played or about to play? Let others know how many courts are open!")

# Strip whitespace from names to avoid subtle mismatch errors
court_names   = [c["name"].strip() for c in COURTS]
selected_name = st.selectbox("Select a court", court_names)

# Safe lookup — returns None instead of crashing if no match is found
selected_court = next(
    (c for c in COURTS if c["name"].strip() == selected_name),
    None
)

if selected_court is None:
    st.error(
        f"Could not match '{selected_name}' to a court. "
        "Try refreshing the page, or check for extra spaces in your Supabase court names."
    )
    st.stop()

open_count = st.slider(
    "How many courts are currently open?",
    min_value=0,
    max_value=selected_court["total_courts"],
    value=min(2, selected_court["total_courts"]),
    step=1,
)

if st.button("✅ Submit Report", type="primary", use_container_width=True):
    # Pass the integer court id to the database — not the name.
    # The foreign key constraint in Supabase ensures only valid court ids
    # can ever be inserted.
    add_report(selected_court["id"], open_count)
    st.success(
        f"Thanks! Reported **{open_count}/{selected_court['total_courts']}** "
        f"courts open at {selected_name}."
    )
    st.rerun()


# ── Footer ────────────────────────────────────────────────────────────────────
st.divider()
st.caption("Built with Streamlit · Data is crowd-sourced and may not be perfectly accurate.")
