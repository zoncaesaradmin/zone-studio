#!/usr/bin/env python3
"""Exercise access control and core API against an isolated test stack."""
import base64
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080").rstrip("/")
credentials = {}
for line in Path("secrets/credentials.txt").read_text().splitlines():
    key, value = line.split(": ", 1)
    credentials[key] = value

def call(path, role=None, payload=None, origin=None):
    headers = {}
    if role:
        key = "Editor password" if role == "editor" else "Read-only API password"
        encoded = base64.b64encode(f"{role}:{credentials[key]}".encode()).decode()
        headers["Authorization"] = f"Basic {encoded}"
    if origin:
        headers["Origin"] = origin
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(base + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()

def expect(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label}: expected {expected}, received {actual}")
    print(label + ": passed")

shape = {"type": "Polygon", "coordinates": [[[73, 18], [73.01, 18], [73.01, 18.01], [73, 18.01], [73, 18]]]}
body = {"p_name": "Smoke test zone", "p_description": "", "p_geometry": shape}
expect(call("/")[0], 401, "Anonymous UI denied")
expect(call("/api/zones")[0], 401, "Anonymous API denied")
expect(call("/", "editor")[0], 200, "Editor UI access")
expect(call("/api/zones", "reader")[0], 200, "Reader API access")
expect(call("/api/rpc/save_zone", "reader", body)[0], 401, "Reader write denied")
expect(call("/api/editor/rpc/save_zone", "reader", body, base)[0], 401, "Reader editor-route access denied")
expect(call("/api/editor/rpc/save_zone", "editor", body, "http://untrusted.example")[0], 403, "Cross-origin write denied")
code, raw = call("/api/editor/rpc/save_zone", "editor", body, base)
expect(code, 200, "Editor polygon save")
zone_id = json.loads(raw)
code, raw = call("/api/rpc/identify", "reader", {"p_lat": 18.005, "p_lon": 73.005})
expect(code, 200, "Coordinate identify")
if not any(item["id"] == zone_id for item in json.loads(raw)):
    raise SystemExit("Saved zone not found at its interior coordinate")
code, raw = call("/api/rpc/export_zones", "reader")
expect(code, 200, "GeoJSON export")
if not any(item["id"] == zone_id for item in json.loads(raw)["features"]):
    raise SystemExit("Saved zone missing from export")
print("Core HTTP smoke checks passed.")
