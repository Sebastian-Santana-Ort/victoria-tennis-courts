# db.py
# Handles all database operations using Supabase (PostgreSQL in the cloud).
# Reports are stored permanently and never reset.
#
# Supabase 'reports' table must have these columns:
#   id            (int8, auto-generated)
#   court_id      (int8, foreign key → courts.id)
#   open_courts   (int8)
#   reported_at   (timestamptz, default: now())  ← set by the database automatically

import streamlit as st
from supabase import create_client
from datetime import datetime, timedelta, timezone


# ── Connect to Supabase ───────────────────────────────────────────────────────

def get_client():
    """Create and return a Supabase client using credentials from secrets.toml."""
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


# ── Write a report ────────────────────────────────────────────────────────────

def add_report(court_id: int, open_courts: int):
    """
    Save a new availability report for a court.
    Note: reported_at is NOT sent here — Supabase fills it in automatically
    using the now() default on the timestamptz column.
    """
    client = get_client()
    client.table("reports").insert({
        "court_id": court_id,
        "open_courts": open_courts,
    }).execute()


# ── Read reports ──────────────────────────────────────────────────────────────

def get_latest_report(court_id: int):
    """
    Return the most recent report for a court submitted within the last 2 hours.
    Returns a dict with 'open_courts' and 'reported_at', or None if no recent report.
    """
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    client = get_client()

    response = (
        client.table("reports")
        .select("open_courts, reported_at")
        .eq("court_id", court_id)
        .gte("reported_at", cutoff)
        .order("reported_at", desc=True)
        .limit(1)
        .execute()
    )

    if response.data:
        return response.data[0]
    return None


def get_all_latest_reports(court_ids: list):
    """
    Return the latest recent report for each court.
    Returns a dict mapping court_id -> report dict (or None).
    """
    results = {}
    for court_id in court_ids:
        results[court_id] = get_latest_report(court_id)
    return results


# ── Historical data (for modelling) ──────────────────────────────────────────

def get_all_reports():
    """
    Fetch every report ever submitted.
    Useful for building peak-time prediction models in R or Python.
    Returns a list of dicts with court_id, open_courts, reported_at.
    """
    client = get_client()
    response = (
        client.table("reports")
        .select("court_id, open_courts, reported_at")
        .order("reported_at", desc=False)
        .execute()
    )
    return response.data


# ── Utilities ─────────────────────────────────────────────────────────────────

def pretty_time_ago(iso_timestamp: str) -> str:
    """
    Convert a timestamptz ISO string (e.g. '2026-03-29T14:32:00+00:00')
    to a human-readable 'X min ago' string.
    Uses timezone-aware datetimes to avoid comparison errors.
    """
    reported = datetime.fromisoformat(iso_timestamp).astimezone(timezone.utc)
    now      = datetime.now(timezone.utc)
    diff     = now - reported
    minutes  = int(diff.total_seconds() / 60)

    if minutes < 1:
        return "just now"
    elif minutes == 1:
        return "1 min ago"
    elif minutes < 60:
        return f"{minutes} min ago"
    else:
        hours = minutes // 60
        return f"{hours} hr ago"
