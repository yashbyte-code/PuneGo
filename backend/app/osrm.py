"""OSRM routing client with deterministic haversine fallback."""

from __future__ import annotations

import math
from typing import Literal

import httpx

from app.config import load_config


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters between two WGS84 coordinates."""
    r = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


_osrm_cache: dict[tuple, tuple[float, float, list[list[float]], bool]] = {}


async def get_osrm_route(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    profile: Literal["foot", "driving"] = "foot",
) -> tuple[float, float, list[list[float]], bool]:
    """Return (distance_m, duration_min, geometry_latlon, is_fallback).

    Uses OSRM public/configured endpoint and falls back to detour-adjusted
    haversine if OSRM is unreachable or times out.
    """
    cache_key = (round(lat1, 4), round(lon1, 4), round(lat2, 4), round(lon2, 4), profile)
    if cache_key in _osrm_cache:
        return _osrm_cache[cache_key]

    cfg = load_config()
    base_url = cfg["external_apis"]["osrm_base_url"].rstrip("/")
    osrm_profile = "foot" if profile == "foot" else "driving"
    url = f"{base_url}/route/v1/{osrm_profile}/{lon1},{lat1};{lon2},{lat2}"
    params = {"overview": "full", "geometries": "geojson"}

    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                routes = data.get("routes") or []
                if routes:
                    r0 = routes[0]
                    dist_m = float(r0["distance"])
                    dur_min = float(r0["duration"]) / 60.0
                    # OSRM demo server sometimes uses car speeds for 'foot'; enforce realistic walk speed if needed
                    if profile == "foot":
                        min_walk_min = (dist_m / 1000.0) / cfg["walking"]["fallback_speed_kmh"] * 60.0
                        dur_min = max(dur_min, min_walk_min)
                    coords = r0.get("geometry", {}).get("coordinates", [])
                    geometry = [[c[1], c[0]] for c in coords] if coords else [[lat1, lon1], [lat2, lon2]]
                    res = (dist_m, round(dur_min, 1), geometry, False)
                    _osrm_cache[cache_key] = res
                    return res
    except Exception:
        pass

    # Deterministic fallback
    straight_m = haversine_m(lat1, lon1, lat2, lon2)
    detour = float(cfg["walking"]["fallback_detour_factor"])
    dist_m = straight_m * detour
    speed_kmh = float(cfg["walking"]["fallback_speed_kmh"]) if profile == "foot" else 22.0
    dur_min = (dist_m / 1000.0) / speed_kmh * 60.0
    res = (round(dist_m, 1), round(max(dur_min, 1.0), 1), [[lat1, lon1], [lat2, lon2]], True)
    _osrm_cache[cache_key] = res
    return res
