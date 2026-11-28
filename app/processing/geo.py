import math

EARTH_RADIUS_M = 6_371_000


def distance_m(
    lat1: float | None, lng1: float | None,
    lat2: float | None, lng2: float | None,
) -> float | None:
    """Straight-line distance in metres (haversine). None if a coordinate is missing."""
    if None in (lat1, lng1, lat2, lng2):
        return None

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lng2 - lng1)

    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))