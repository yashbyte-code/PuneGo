"""GTFS loader and in-memory transit network index for Pune Metro and PMPML."""

from __future__ import annotations

import csv
import io
import math
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from app.config import ROOT_DIR
from app.osrm import haversine_m


def parse_gtfs_time_sec(value: str) -> int | None:
    """Parse HH:MM:SS (supporting >=24:00:00) into seconds since midnight."""
    parts = value.strip().split(":")
    if len(parts) != 3:
        return None
    try:
        h, m, s = int(parts[0]), int(parts[1]), int(parts[2])
        return h * 3600 + m * 60 + s
    except ValueError:
        return None


def format_sec_to_hhmm(sec: int) -> str:
    """Format seconds since midnight to HH:MM (24-hour, wrapping past 24h)."""
    sec = sec % 86400
    h = sec // 3600
    m = (sec % 3600) // 60
    return f"{h:02d}:{m:02d}"


@dataclass(frozen=True)
class Stop:
    stop_id: str
    raw_id: str
    name: str
    lat: float
    lon: float
    mode: Literal["metro", "bus"]


@dataclass(frozen=True)
class RouteInfo:
    route_id: str
    short_name: str
    long_name: str
    color: str
    mode: Literal["metro", "bus"]


@dataclass
class TripSchedule:
    trip_id: str
    route_id: str
    stop_ids: list[str]
    arrivals: list[int]
    departures: list[int]


@dataclass
class RoutePattern:
    pattern_id: str
    route_id: str
    stop_ids: list[str]
    trips: list[TripSchedule] = field(default_factory=list)


class TransitNetwork:
    """In-memory RAPTOR-ready transit network built from GTFS zip archives."""

    def __init__(self) -> None:
        self.stops: dict[str, Stop] = {}
        self.routes: dict[str, RouteInfo] = {}
        self.patterns: dict[str, RoutePattern] = {}
        self.stop_to_patterns: dict[str, set[str]] = defaultdict(set)
        self.transfers: dict[str, list[tuple[str, float]]] = defaultdict(list)
        # Official Metro station-to-station fare lookup: (origin_raw_stop_id, dest_raw_stop_id) -> float
        self.metro_od_fares: dict[tuple[str, str], float] = {}
        self._grid: dict[tuple[int, int], list[str]] = defaultdict(list)
        self._cell_deg = 0.005  # ~550m

    def _grid_key(self, lat: float, lon: float) -> tuple[int, int]:
        return (int(math.floor(lat / self._cell_deg)), int(math.floor(lon / self._cell_deg)))

    def load_gtfs_zip(self, zip_path: Path, mode: Literal["metro", "bus"]) -> None:
        """Load stops, routes, trips, stop_times, and optional fares from a GTFS zip."""
        if not zip_path.exists():
            raise FileNotFoundError(f"GTFS archive missing: {zip_path}")

        prefix = f"{mode}:"
        with zipfile.ZipFile(zip_path, "r") as zf:
            # 1. Stops
            with zf.open("stops.txt") as f:
                for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                    raw_id = row["stop_id"].strip()
                    sid = prefix + raw_id
                    try:
                        lat = float(row["stop_lat"])
                        lon = float(row["stop_lon"])
                    except (KeyError, ValueError):
                        continue
                    stop = Stop(
                        stop_id=sid,
                        raw_id=raw_id,
                        name=row.get("stop_name", raw_id).strip(),
                        lat=lat,
                        lon=lon,
                        mode=mode,
                    )
                    self.stops[sid] = stop
                    self._grid[self._grid_key(lat, lon)].append(sid)

            # 2. Routes
            with zf.open("routes.txt") as f:
                for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                    rid = prefix + row["route_id"].strip()
                    color = row.get("route_color", "").strip()
                    if color and not color.startswith("#"):
                        color = "#" + color
                    self.routes[rid] = RouteInfo(
                        route_id=rid,
                        short_name=(row.get("route_short_name") or "").strip(),
                        long_name=(row.get("route_long_name") or "").strip(),
                        color=color or ("#7b3f98" if mode == "metro" else "#e65100"),
                        mode=mode,
                    )

            # 3. Trips
            trip_route: dict[str, str] = {}
            with zf.open("trips.txt") as f:
                for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                    tid = prefix + row["trip_id"].strip()
                    rid = prefix + row["route_id"].strip()
                    if rid in self.routes:
                        trip_route[tid] = rid

            # 4. Stop times grouped by trip
            raw_trip_stops: dict[str, list[tuple[int, str, int, int]]] = defaultdict(list)
            with zf.open("stop_times.txt") as f:
                for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                    tid = prefix + row["trip_id"].strip()
                    if tid not in trip_route:
                        continue
                    sid = prefix + row["stop_id"].strip()
                    if sid not in self.stops:
                        continue
                    arr = parse_gtfs_time_sec(row.get("arrival_time", ""))
                    dep = parse_gtfs_time_sec(row.get("departure_time", ""))
                    if arr is None and dep is None:
                        continue
                    arr = arr if arr is not None else dep
                    dep = dep if dep is not None else arr
                    try:
                        seq = int(row["stop_sequence"])
                    except (KeyError, ValueError):
                        continue
                    raw_trip_stops[tid].append((seq, sid, arr, dep))

            # 4b. Expand frequencies.txt if present (e.g. Pune Metro Line 3 Pink Line headways)
            freq_trips: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
            if "frequencies.txt" in zf.namelist():
                with zf.open("frequencies.txt") as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                        tid = prefix + row["trip_id"].strip()
                        st = parse_gtfs_time_sec(row.get("start_time", ""))
                        et = parse_gtfs_time_sec(row.get("end_time", ""))
                        try:
                            hw = int(row.get("headway_secs", "0"))
                        except ValueError:
                            hw = 0
                        if tid in raw_trip_stops and st is not None and et is not None and hw > 0:
                            freq_trips[tid].append((st, et, hw))

            # Group trips into identical stop-sequence patterns for RAPTOR speed
            for tid, entries in raw_trip_stops.items():
                if len(entries) < 2:
                    continue
                entries.sort(key=lambda x: x[0])
                stop_ids = tuple(e[1] for e in entries)
                arrivals = [e[2] for e in entries]
                departures = [e[3] for e in entries]
                rid = trip_route[tid]
                pid = f"{rid}|{hash(stop_ids)}"
                if pid not in self.patterns:
                    self.patterns[pid] = RoutePattern(
                        pattern_id=pid,
                        route_id=rid,
                        stop_ids=list(stop_ids),
                    )
                    for sid in stop_ids:
                        self.stop_to_patterns[sid].add(pid)

                if tid in freq_trips:
                    base_dep = departures[0]
                    arr_offsets = [a - base_dep for a in arrivals]
                    dep_offsets = [d - base_dep for d in departures]
                    seen_starts: set[int] = set()
                    for st, et, hw in freq_trips[tid]:
                        cur = st
                        idx_f = 0
                        while cur <= et:
                            if cur not in seen_starts:
                                seen_starts.add(cur)
                                self.patterns[pid].trips.append(
                                    TripSchedule(
                                        trip_id=f"{tid}@{cur}",
                                        route_id=rid,
                                        stop_ids=list(stop_ids),
                                        arrivals=[cur + o for o in arr_offsets],
                                        departures=[cur + o for o in dep_offsets],
                                    )
                                )
                            cur += hw
                            idx_f += 1
                else:
                    self.patterns[pid].trips.append(
                        TripSchedule(
                            trip_id=tid,
                            route_id=rid,
                            stop_ids=list(stop_ids),
                            arrivals=arrivals,
                            departures=departures,
                        )
                    )

            # 5. Official Metro fare_attributes + fare_rules if present
            if mode == "metro" and "fare_attributes.txt" in zf.namelist() and "fare_rules.txt" in zf.namelist():
                fare_prices: dict[str, float] = {}
                with zf.open("fare_attributes.txt") as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                        try:
                            fare_prices[row["fare_id"].strip()] = float(row["price"])
                        except (KeyError, ValueError):
                            continue
                with zf.open("fare_rules.txt") as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                        fid = row.get("fare_id", "").strip()
                        orig = row.get("origin_id", "").strip()
                        dest = row.get("destination_id", "").strip()
                        if fid in fare_prices and orig and dest:
                            self.metro_od_fares[(orig, dest)] = fare_prices[fid]

        # Sort trips in each pattern by first departure time
        for pat in self.patterns.values():
            pat.trips.sort(key=lambda t: t.departures[0])

    def build_transfers(self, max_transfer_walk_m: float = 350.0) -> None:
        """Precompute walkable transfer footpaths between nearby stops (including bus<->metro)."""
        self.transfers.clear()
        for sid, stop in self.stops.items():
            # Metro-to-metro at same/nearby hub (e.g. District Court) gets generous 400m
            radius = 450.0 if stop.mode == "metro" else max_transfer_walk_m
            nearby = self.find_nearby_stops(stop.lat, stop.lon, radius_m=radius, limit=16)
            for other, dist_m in nearby:
                if other.stop_id != sid:
                    self.transfers[sid].append((other.stop_id, dist_m))

    def find_nearby_stops(
        self,
        lat: float,
        lon: float,
        radius_m: float = 1200.0,
        limit: int = 25,
    ) -> list[tuple[Stop, float]]:
        """Return stops within radius_m sorted by distance."""
        cell_span = max(1, int(math.ceil((radius_m / 111_000.0) / self._cell_deg)))
        gx, gy = self._grid_key(lat, lon)
        candidates: list[tuple[Stop, float]] = []
        for dx in range(-cell_span, cell_span + 1):
            for dy in range(-cell_span, cell_span + 1):
                for sid in self._grid.get((gx + dx, gy + dy), ()):
                    stop = self.stops[sid]
                    d = haversine_m(lat, lon, stop.lat, stop.lon)
                    if d <= radius_m:
                        candidates.append((stop, d))
        candidates.sort(key=lambda x: x[1])
        return candidates[:limit]


_cached_network: TransitNetwork | None = None


def get_transit_network() -> TransitNetwork:
    """Load and cache the Pune Metro + PMPML GTFS transit network."""
    global _cached_network
    if _cached_network is not None:
        return _cached_network

    net = TransitNetwork()
    metro_zip = ROOT_DIR / "data" / "raw" / "metro.zip"
    bus_zip = ROOT_DIR / "data" / "raw" / "bus.zip"
    if metro_zip.exists():
        net.load_gtfs_zip(metro_zip, mode="metro")
    if bus_zip.exists():
        net.load_gtfs_zip(bus_zip, mode="bus")
    net.build_transfers(max_transfer_walk_m=350.0)
    _cached_network = net
    return net
