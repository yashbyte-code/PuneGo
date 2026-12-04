"""Geocoding for Pune via local GTFS stops, Nominatim (1 req/s), and Photon fallback."""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING

import httpx

from app.config import load_config
from app.models import GeocodeResult

if TYPE_CHECKING:
    from app.gtfs_loader import TransitNetwork

_nominatim_lock = asyncio.Lock()
_last_nominatim_ts: float = 0.0


async def geocode_pune(
    query: str,
    network: TransitNetwork | None = None,
    limit: int = 6,
) -> list[GeocodeResult]:
    """Search Pune places using local GTFS stops first, then Nominatim/Photon."""
    q = query.strip()
    if not q:
        return []

    results: list[GeocodeResult] = []
    seen_coords: set[tuple[int, int]] = set()

    def _add(res: GeocodeResult) -> None:
        key = (round(res.lat * 1000), round(res.lon * 1000))
        if key not in seen_coords:
            seen_coords.add(key)
            results.append(res)

    # 1. Local GTFS stops & stations match (instant, zero network cost)
    if network is not None:
        ql = q.lower()
        # Prefer metro stations first, then exact/prefix bus stop matches
        metro_matches = []
        bus_matches = []
        for stop in network.stops.values():
            nl = stop.name.lower()
            if ql in nl:
                score = (0 if nl == ql else 1 if nl.startswith(ql) else 2, len(stop.name))
                item = GeocodeResult(
                    name=stop.name,
                    display_name=f"{stop.name} ({'Pune Metro' if stop.mode == 'metro' else 'PMPML Bus Stop'})",
                    lat=stop.lat,
                    lon=stop.lon,
                    source="gtfs",
                )
                if stop.mode == "metro":
                    metro_matches.append((score, item))
                else:
                    bus_matches.append((score, item))
        for _, item in sorted(metro_matches, key=lambda x: x[0])[:3]:
            _add(item)
        for _, item in sorted(bus_matches, key=lambda x: x[0])[:2]:
            _add(item)

    if len(results) >= limit:
        return results[:limit]

    cfg = load_config()
    bbox = cfg["city"]["bbox"]
    ext = cfg["external_apis"]

    # 2. Nominatim (respecting ~1 req/sec rate limit & User-Agent)
    global _last_nominatim_ts
    try:
        async with _nominatim_lock:
            now = time.monotonic()
            wait = float(ext["nominatim_min_interval_sec"]) - (now - _last_nominatim_ts)
            if wait > 0:
                await asyncio.sleep(wait)
            _last_nominatim_ts = time.monotonic()

            params = {
                "q": f"{q}, Pune, India" if "pune" not in q.lower() else q,
                "format": "jsonv2",
                "limit": limit,
                "viewbox": f"{bbox['min_lon']},{bbox['max_lat']},{bbox['max_lon']},{bbox['min_lat']}",
                "bounded": 1,
            }
            headers = {"User-Agent": ext["nominatim_user_agent"]}
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(ext["nominatim_url"], params=params, headers=headers)
                if resp.status_code == 200:
                    for item in resp.json():
                        _add(
                            GeocodeResult(
                                name=item.get("name") or q,
                                display_name=item.get("display_name", q),
                                lat=float(item["lat"]),
                                lon=float(item["lon"]),
                                source="nominatim",
                            )
                        )
    except Exception:
        pass

    if len(results) >= limit:
        return results[:limit]

    # 3. Photon fallback
    try:
        params = {
            "q": f"{q} Pune",
            "limit": limit,
            "lat": 18.5204,
            "lon": 73.8567,
        }
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(ext["photon_url"], params=params)
            if resp.status_code == 200:
                for feat in resp.json().get("features", []):
                    props = feat.get("properties", {})
                    coords = feat.get("geometry", {}).get("coordinates", [])
                    if len(coords) >= 2:
                        lon, lat = float(coords[0]), float(coords[1])
                        if bbox["min_lat"] <= lat <= bbox["max_lat"] and bbox["min_lon"] <= lon <= bbox["max_lon"]:
                            name = props.get("name") or q
                            parts = [p for p in [name, props.get("locality"), props.get("city")] if p]
                            _add(
                                GeocodeResult(
                                    name=name,
                                    display_name=", ".join(dict.fromkeys(parts)),
                                    lat=lat,
                                    lon=lon,
                                    source="photon",
                                )
                            )
    except Exception:
        pass

    return results[:limit]
