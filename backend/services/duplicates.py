import math

EARTH_RADIUS_M = 6_371_000.0
DEFAULT_RADIUS_M = 50.0


def haversine_meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate great-circle distance in meters between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_M * c


def find_nearby_open_complaints(
    rows: list[dict],
    lat: float,
    lng: float,
    category: str,
    radius_m: float = DEFAULT_RADIUS_M,
) -> list[dict]:
    """Return non-resolved complaints in the same category within radius_m, closest first."""
    matches: list[dict] = []
    for row in rows:
        if row.get("category") != category or row.get("status") == "Resolved":
            continue
        row_lat = row.get("lat")
        row_lng = row.get("lng")
        if row_lat is None or row_lng is None:
            continue
        dist = haversine_meters(lat, lng, float(row_lat), float(row_lng))
        if dist <= radius_m:
            matches.append({**row, "distance_m": round(dist, 1)})

    matches.sort(key=lambda item: item["distance_m"])
    return matches
