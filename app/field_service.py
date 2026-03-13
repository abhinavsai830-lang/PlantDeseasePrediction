import json
from datetime import datetime, timedelta, timezone
from urllib import parse as urlparse
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError

import numpy as np


def fetch_weather(lat, lon):
    try:
        params = urlparse.urlencode({
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code",
            "timezone": "auto",
        })
        url = f"https://api.open-meteo.com/v1/forecast?{params}"
        req = urlrequest.Request(url, headers={"User-Agent": "PlantAI/1.0"})
        with urlrequest.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        current = payload.get("current", {})
        return {
            "temperature_c": current.get("temperature_2m"),
            "humidity_pct": current.get("relative_humidity_2m"),
            "precipitation_mm": current.get("precipitation"),
            "weather_code": current.get("weather_code"),
        }
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return {
            "temperature_c": None,
            "humidity_pct": None,
            "precipitation_mm": None,
            "weather_code": None,
        }


def fetch_location_label(lat, lon):
    try:
        params = urlparse.urlencode({
            "format": "jsonv2",
            "lat": lat,
            "lon": lon,
            "zoom": 10,
            "addressdetails": 1,
        })
        url = f"https://nominatim.openstreetmap.org/reverse?{params}"
        req = urlrequest.Request(url, headers={"User-Agent": "PlantAI/1.0"})
        with urlrequest.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        address = payload.get("address", {})
        city = address.get("city") or address.get("town") or address.get("village") or address.get("county")
        state = address.get("state")
        country = address.get("country")
        parts = [p for p in [city, state, country] if p]
        return ", ".join(parts) if parts else "Current location"
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return "Current location"


def haversine_km(lat1, lon1, lat2, lon2):
    p = np.pi / 180.0
    a = 0.5 - np.cos((lat2 - lat1) * p) / 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * (1 - np.cos((lon2 - lon1) * p)) / 2
    return 12742 * np.arcsin(np.sqrt(a))


def log_local_alert_case(lat, lon, disease, severity, confidence, alerts_path, alerts_lock, read_alert_cases_fn, write_alert_cases_fn):
    case = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "lat": lat,
        "lon": lon,
        "disease": disease,
        "severity": severity,
        "confidence": confidence,
    }
    with alerts_lock:
        cases = read_alert_cases_fn(alerts_path)
        cases.append(case)
        write_alert_cases_fn(alerts_path, cases)


def summarize_local_hotspot(lat, lon, alerts_path, alerts_lock, read_alert_cases_fn, radius_km=25, within_hours=168):
    with alerts_lock:
        cases = read_alert_cases_fn(alerts_path)

    cutoff = datetime.now(timezone.utc) - timedelta(hours=within_hours)
    nearby = []
    for case in cases:
        try:
            ts = datetime.fromisoformat(case.get("timestamp"))
            c_lat = float(case.get("lat"))
            c_lon = float(case.get("lon"))
        except (TypeError, ValueError):
            continue

        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts < cutoff:
            continue

        dist = float(haversine_km(lat, lon, c_lat, c_lon))
        if dist <= radius_km:
            nearby.append(case)

    severe_count = sum(1 for c in nearby if c.get("severity") == "High")
    total = len(nearby)
    disease_counts = {}
    for c in nearby:
        disease = c.get("disease") or "Unknown"
        disease_counts[disease] = disease_counts.get(disease, 0) + 1
    top = sorted(disease_counts.items(), key=lambda x: x[1], reverse=True)[:3]

    if severe_count >= 4 or total >= 10:
        level = "High"
        message = "High local disease activity detected. Immediate monitoring is recommended."
    elif severe_count >= 2 or total >= 5:
        level = "Moderate"
        message = "Moderate local disease activity detected. Increase scouting frequency."
    elif total > 0:
        level = "Low"
        message = "Low local disease activity detected. Continue regular monitoring."
    else:
        level = "Minimal"
        message = "No recent nearby alerts found."

    return {
        "level": level,
        "message": message,
        "nearby_cases": total,
        "high_severity_cases": severe_count,
        "top_diseases": [{"name": name, "count": count} for name, count in top],
    }


def fetch_nearby_stores(lat, lon, radius_m=6000, limit=8):
    query = f"""
    [out:json][timeout:20];
    (
      node(around:{radius_m},{lat},{lon})["shop"~"agrarian|farm|garden_centre|doityourself|florist"];
      node(around:{radius_m},{lat},{lon})["amenity"="pharmacy"];
    );
    out center;
    """
    try:
        encoded = urlparse.urlencode({"data": query})
        req = urlrequest.Request(
            "https://overpass-api.de/api/interpreter",
            data=encoded.encode("utf-8"),
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "PlantAI/1.0",
            },
            method="POST",
        )
        with urlrequest.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))

        stores = []
        for element in payload.get("elements", []):
            e_lat = element.get("lat")
            e_lon = element.get("lon")
            if e_lat is None or e_lon is None:
                continue

            tags = element.get("tags", {})
            name = tags.get("name") or "Nearby crop-care store"
            kind = tags.get("shop") or tags.get("amenity") or "store"
            dist_km = float(haversine_km(lat, lon, e_lat, e_lon))
            stores.append({
                "name": name,
                "type": kind.replace("_", " ").title(),
                "lat": e_lat,
                "lon": e_lon,
                "distance_km": round(dist_km, 2),
                "maps_url": f"https://www.google.com/maps/dir/?api=1&destination={e_lat},{e_lon}",
            })

        stores.sort(key=lambda x: x["distance_km"])
        return stores[:limit]
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return []
