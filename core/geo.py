"""User-triggered, cached OpenStreetMap Nominatim geocoding.
Use only for low-volume prototype lookups; follow the OSMF policy.
"""
import requests
import streamlit as st

@st.cache_data(ttl=86400, show_spinner=False)
def geocode_address(address: str):
    url = "https://nominatim.openstreetmap.org/search"
    headers = {
        "User-Agent": "CivicAI-PS17-HackathonPrototype/1.0 (student civic grievance demo)"
    }
    params = {"q": address, "format": "jsonv2", "limit": 1, "addressdetails": 1}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=12)
        response.raise_for_status()
        results = response.json()
        if not results:
            return None
        item = results[0]
        return {
            "lat": float(item["lat"]),
            "lon": float(item["lon"]),
            "display_name": item.get("display_name", address)
        }
    except (requests.RequestException, ValueError, KeyError, IndexError):
        return None
