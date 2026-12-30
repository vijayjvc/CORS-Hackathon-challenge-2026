import json
from pathlib import Path

out = Path("mock_data")
out.mkdir(exist_ok=True)

cors_stations = {
    "type": "FeatureCollection",
    "features": [
        {"type": "Feature", "properties": {"code": "MOCK-RAN", "mandal": "Ranastalam", "source_type": "MOCK"}, "geometry": {"type": "Point", "coordinates": [83.694, 18.144]}},
        {"type": "Feature", "properties": {"code": "MOCK-PAL", "mandal": "Palasa", "source_type": "MOCK"}, "geometry": {"type": "Point", "coordinates": [84.410, 18.772]}},
        {"type": "Feature", "properties": {"code": "MOCK-KAN", "mandal": "Kanchili", "source_type": "MOCK"}, "geometry": {"type": "Point", "coordinates": [84.596, 18.967]}},
        {"type": "Feature", "properties": {"code": "MOCK-MEL", "mandal": "Meliaputti", "source_type": "MOCK"}, "geometry": {"type": "Point", "coordinates": [84.170, 18.716]}},
        {"type": "Feature", "properties": {"code": "MOCK-SEE", "mandal": "Seethampeta", "source_type": "MOCK"}, "geometry": {"type": "Point", "coordinates": [83.766, 18.678]}},
    ],
}

pipelines = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"segment_code": "SKL-RAN-001", "material": "HDPE", "diameter_mm": 110, "depth_m": 1.2, "hdop": 0.9, "sync_status": "SYNCED", "source_type": "MOCK"},
            "geometry": {"type": "LineString", "coordinates": [[83.690, 18.142], [83.695, 18.145], [83.701, 18.148]]},
        },
        {
            "type": "Feature",
            "properties": {"segment_code": "SKL-PAL-002", "material": "DI", "diameter_mm": 150, "depth_m": 1.5, "hdop": 1.2, "sync_status": "SYNCED", "source_type": "MOCK"},
            "geometry": {"type": "LineString", "coordinates": [[84.406, 18.770], [84.411, 18.773], [84.416, 18.776]]},
        },
        {
            "type": "Feature",
            "properties": {"segment_code": "SKL-SEE-003", "material": "PVC", "diameter_mm": 90, "depth_m": 0.9, "hdop": 2.9, "sync_status": "OFFLINE_QUEUED", "source_type": "MOCK"},
            "geometry": {"type": "LineString", "coordinates": [[83.762, 18.675], [83.768, 18.679], [83.774, 18.682]]},
        },
    ],
}

(out / "cors_stations.geojson").write_text(json.dumps(cors_stations, indent=2), encoding="utf-8")
(out / "water_pipelines.geojson").write_text(json.dumps(pipelines, indent=2), encoding="utf-8")
print("Generated mock_data GeoJSON files")