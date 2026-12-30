import csv
import io
import json
import math
from pathlib import Path

import folium
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Srikakulam CORS Rural GIS", layout="wide")

DATA_DIR = Path("mock_data")
STATIONS_PATH = DATA_DIR / "cors_stations.geojson"
PIPES_PATH = DATA_DIR / "water_pipelines_scored.geojson"

PRESETS = {
    "Ranastalam (High-Risk Hit)": (18.145000, 83.695000),
    "Palasa (Clear Zone)": (18.770000, 84.410000),
    "Seethampeta (Offline Sync Demo)": (18.730000, 83.820000),
}


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def point_to_polyline_m(lon: float, lat: float, coords: list) -> float:
    if len(coords) < 2:
        return haversine_m(lon, lat, coords[0][0], coords[0][1])
    best = float("inf")
    for i in range(len(coords) - 1):
        x1, y1 = coords[i][0], coords[i][1]
        x2, y2 = coords[i + 1][0], coords[i + 1][1]
        dx, dy = x2 - x1, y2 - y1
        seg_len_sq = dx * dx + dy * dy
        t = 0.0 if seg_len_sq == 0 else max(0.0, min(1.0, ((lon - x1) * dx + (lat - y1) * dy) / seg_len_sq))
        proj_lon = x1 + t * dx
        proj_lat = y1 + t * dy
        best = min(best, haversine_m(lon, lat, proj_lon, proj_lat))
    return best


def dig_safe_verdict(clearance_m: float, sync_status: str) -> str:
    if clearance_m <= 1.5:
        base = "STOP - HIGH RISK"
    elif clearance_m <= 5.0:
        base = "CAUTION - VERIFY DEPTH"
    else:
        base = "CLEAR TO EXCAVATE"

    if sync_status == "OFFLINE_QUEUED" and base != "CLEAR TO EXCAVATE":
        return f"UNVERIFIED - SYNC REQUIRED ({base})"
    return base


def depth_precision_note(depth_m, precision_cm) -> str:
    try:
        d = float(depth_m)
        p_m = float(precision_cm) / 100.0
        if d <= 1.0 and p_m >= 0.01:
            return "Shallow line; confirm depth"
        return "Within nominal RTK band"
    except (TypeError, ValueError):
        return "Check metadata"


stations_data = json.loads(STATIONS_PATH.read_text(encoding="utf-8"))
pipes_data = json.loads(PIPES_PATH.read_text(encoding="utf-8"))

if "exc_lat" not in st.session_state:
    st.session_state.exc_lat = 18.145000
    st.session_state.exc_lon = 83.695000

st.title("Rural Infrastructure & CORS Dig-Safe Prototype (Srikakulam)")
st.caption("Synthetic GeoJSON prototype • Placeholder RTK model pending Survey of India CORS/RINEX swap-in")

col1, col2, col3 = st.columns(3)
col1.metric("CORS Stations", len(stations_data["features"]))
col2.metric("Pipeline Segments", len(pipes_data["features"]))
queued = sum(1 for f in pipes_data["features"] if f["properties"].get("sync_status") == "OFFLINE_QUEUED")
col3.metric("Offline Queued", queued)

c_sync, c_reset = st.columns([2, 1])
if c_sync.button("Sync Offline Queued Segments"):
    for f in pipes_data["features"]:
        if f["properties"].get("sync_status") == "OFFLINE_QUEUED":
            f["properties"]["sync_status"] = "SYNCED"
    PIPES_PATH.write_text(json.dumps(pipes_data, indent=2), encoding="utf-8")
    st.success("Reconciled OFFLINE_QUEUED segments to SYNCED.")
    st.rerun()

if c_reset.button("Reset Demo Offline State"):
    for f in pipes_data["features"]:
        if f["properties"].get("segment_code") == "SKL-SEE-003":
            f["properties"]["sync_status"] = "OFFLINE_QUEUED"
    PIPES_PATH.write_text(json.dumps(pipes_data, indent=2), encoding="utf-8")
    st.info("SKL-SEE-003 restored to OFFLINE_QUEUED for demo.")
    st.rerun()

st.subheader("Dig-Safe Excavation Clearance Check")
p_cols = st.columns(len(PRESETS))
for idx, (label, (plat, plon)) in enumerate(PRESETS.items()):
    if p_cols[idx].button(label, use_container_width=True):
        st.session_state.exc_lat = plat
        st.session_state.exc_lon = plon
        st.rerun()

c_lat, c_lon = st.columns(2)
exc_lat = c_lat.number_input("Proposed Excavation Latitude", key="exc_lat", format="%.6f")
exc_lon = c_lon.number_input("Proposed Excavation Longitude", key="exc_lon", format="%.6f")

rows = []
for f in pipes_data["features"]:
    props = f["properties"]
    sync_status = props.get("sync_status", "SYNCED")
    dist_m = point_to_polyline_m(exc_lon, exc_lat, f["geometry"]["coordinates"])
    rows.append({
        "Segment": props["segment_code"],
        "Material": props.get("material"),
        "Depth (m)": props.get("depth_m"),
        "Nearest CORS": props.get("nearest_cors"),
        "Precision (cm)": props.get("precision_cm"),
        "Sync Status": sync_status,
        "Clearance (m)": round(dist_m, 2),
        "Verdict": dig_safe_verdict(dist_m, sync_status),
        "Depth Note": depth_precision_note(props.get("depth_m"), props.get("precision_cm")),
    })

rows.sort(key=lambda r: r["Clearance (m)"])
st.dataframe(rows, use_container_width=True)

csv_buf = io.StringIO()
if rows:
    writer = csv.DictWriter(csv_buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

st.download_button(
    label="Download Clearance Slip (CSV)",
    data=csv_buf.getvalue(),
    file_name="dig_safe_clearance_srikakulam.csv",
    mime="text/csv",
)

m = folium.Map(location=[exc_lat, exc_lon], zoom_start=12)
folium.CircleMarker(
    [exc_lat, exc_lon], radius=8, color="black", fill=True, fill_color="red", popup="Excavation Point"
).add_to(m)

for f in stations_data["features"]:
    lon, lat = f["geometry"]["coordinates"]
    p = f["properties"]
    folium.Marker(
        [lat, lon],
        popup=f"{p['code']} ({p['mandal']})",
        icon=folium.Icon(color="blue", icon="tower-cell", prefix="fa"),
    ).add_to(m)

for f in pipes_data["features"]:
    latlon = [[c[1], c[0]] for c in f["geometry"]["coordinates"]]
    p = f["properties"]
    color = "orange" if p.get("sync_status") == "OFFLINE_QUEUED" else "green"
    folium.PolyLine(
        latlon,
        color=color,
        weight=5,
        popup=f"{p['segment_code']} | {p['precision_cm']} cm | {p['sync_status']}",
    ).add_to(m)

st_folium(m, use_container_width=True, height=450)

