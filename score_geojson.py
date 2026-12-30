import json
import math
from pathlib import Path

def haversine_km(lon1, lat1, lon2, lat2):
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

mock_dir = Path("mock_data")
stations_data = json.loads((mock_dir / "cors_stations.geojson").read_text(encoding="utf-8"))
pipes_data = json.loads((mock_dir / "water_pipelines.geojson").read_text(encoding="utf-8"))

stations = [
    (f["properties"]["code"], f["properties"]["mandal"], f["geometry"]["coordinates"])
    for f in stations_data["features"]
]

for feature in pipes_data["features"]:
    coords = feature["geometry"]["coordinates"]
    mid_lon = sum(c[0] for c in coords) / len(coords)
    mid_lat = sum(c[1] for c in coords) / len(coords)

    nearest_code, nearest_mandal, best_km = None, None, float("inf")
    for code, mandal, (slon, slat) in stations:
        d = haversine_km(mid_lon, mid_lat, slon, slat)
        if d < best_km:
            best_km, nearest_code, nearest_mandal = d, code, mandal

    hdop = feature["properties"].get("hdop", 1.0)
    precision_cm = round(1.0 + (best_km * 0.1) * hdop, 2)
    if precision_cm <= 2.0:
        tier = "HIGH"
    elif precision_cm <= 5.0:
        tier = "MEDIUM"
    else:
        tier = "LOW"

    feature["properties"].update({
        "nearest_cors": nearest_code,
        "cors_mandal": nearest_mandal,
        "baseline_km": round(best_km, 2),
        "precision_cm": precision_cm,
        "confidence_tier": tier,
    })

out_path = mock_dir / "water_pipelines_scored.geojson"
out_path.write_text(json.dumps(pipes_data, indent=2), encoding="utf-8")
print(f"Saved {out_path}")
for f in pipes_data["features"]:
    p = f["properties"]
    print(f"{p['segment_code']} -> {p['nearest_cors']} ({p['baseline_km']} km) | {p['precision_cm']} cm | {p['confidence_tier']} | {p['sync_status']}")
