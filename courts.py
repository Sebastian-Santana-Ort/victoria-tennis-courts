# courts.py
# Fetches the list of courts from Supabase.
# The courts table is the single source of truth for court names,
# coordinates, and total number of courts at each location.
#
# Make sure your Supabase 'courts' table has these columns:
#   id            (int8, auto-generated)
#   name          (text)
#   lat           (float8)
#   lng           (float8)
#   total_courts  (int8)

import streamlit as st
from supabase import create_client


def get_courts():
    """
    Fetch all courts from Supabase, ordered alphabetically by name.
    Returns a list of dicts, e.g.:
      [{"id": 1, "name": "Banfield", "lat": 48.43, "lng": -123.37, "total_courts": 4}, ...]
    """
    url    = st.secrets["SUPABASE_URL"]
    key    = st.secrets["SUPABASE_KEY"]
    client = create_client(url, key)

    response = (
        client.table("courts")
        .select("name, id, lat, lng, total_courts")
        .order("name")
        .execute()
    )
    
    
    return response.data

