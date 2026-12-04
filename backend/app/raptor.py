"""Multi-modal RAPTOR transit router over Pune Metro + PMPML GTFS and OSRM walking."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from app.config import load_config
from app.fares import lookup_metro_fare, lookup_pmpml_fare
from app.gtfs_loader import TransitNetwork, TripSchedule, format_sec_to_hhmm
from app.models import JourneyOption, LatLng, RouteLeg
from app.osrm import get_osrm_route, haversine_m


@dataclass
class _Label:
    arrival_sec: int
    prev_stop: str | None = None
    trip: TripSchedule | None = None
    board_stop: str | None = None
    board_sec: int = 0
    is_transfer_walk: bool = False
    walk_dist_m: float = 0.0


def _reconstruct_legs(
    dest_stop: str,
    round_idx: int,
    labels: list[dict[str, _Label]],
    network: TransitNetwork,
) -> list[dict] | None:
    """Backtrack RAPTOR labels from dest_stop at round_idx to origin."""
    raw_steps: list[dict] = []
    curr_stop = dest_stop
    curr_round = round_idx

    while curr_round >= 0 and curr_stop in labels[curr_round]:
        lbl = labels[curr_round][curr_stop]
        if lbl.prev_stop is None and lbl.trip is None:
            # Origin access stop
            break
        if lbl.is_transfer_walk:
            raw_steps.append(
                {
                    "type": "transfer_walk",
                    "from_stop": lbl.prev_stop,
                    "to_stop": curr_stop,
                    "dist_m": lbl.walk_dist_m,
                    "arr_sec": lbl.arrival_sec,
                    "dep_sec": lbl.board_sec,
                }
            )
            curr_stop = lbl.prev_stop  # same round (walked after alighting)
        elif lbl.trip is not None and lbl.board_stop is not None:
            raw_steps.append(
                {
                    "type": "transit",
                    "trip": lbl.trip,
                    "from_stop": lbl.board_stop,
                    "to_stop": curr_stop,
                    "dep_sec": lbl.board_sec,
                    "arr_sec": lbl.arrival_sec,
                }
            )
            curr_stop = lbl.board_stop
            curr_round -= 1
        else:
            break

    if not raw_steps:
        return None
    raw_steps.reverse()
    return raw_steps


def _run_raptor_pass(
    network: TransitNetwork,
    origin_access: list[tuple[str, float, int]],  # (stop_id, dist_m, walk_sec)
    dest_egress: dict[str, tuple[float, int]],    # stop_id -> (dist_m, walk_sec)
    dep_sec: int,
    max_transfers: int,
    min_transfer_sec: int,
    dep_window_sec: int,
    walk_speed_mps: float,
    allowed_modes: set[str] | None = None,
) -> list[tuple[int, int, str, list[dict]]]:
    """Run RAPTOR rounds and return candidate (total_arr_sec, transfers, egress_stop_id, steps)."""
    max_rounds = max_transfers + 1
    labels: list[dict[str, _Label]] = [defaultdict(lambda: _Label(arrival_sec=10**9)) for _ in range(max_rounds + 1)]
    best_arr: dict[str, int] = defaultdict(lambda: 10**9)

    marked_stops: set[str] = set()
    for sid, dist_m, walk_sec in origin_access:
        arr = dep_sec + walk_sec
        labels[0][sid] = _Label(arrival_sec=arr, walk_dist_m=dist_m)
        best_arr[sid] = arr
        marked_stops.add(sid)

    candidates: list[tuple[int, int, str, list[dict]]] = []

    for k in range(1, max_rounds + 1):
        # Copy previous round's best arrivals? No, keep per-round labels clean for backtracking
        # Collect patterns serving marked_stops
        q_patterns: dict[str, int] = {}  # pattern_id -> earliest marked stop index
        for sid in marked_stops:
            for pid in network.stop_to_patterns.get(sid, ()):
                pat = network.patterns[pid]
                if allowed_modes and network.routes[pat.route_id].mode not in allowed_modes:
                    continue
                try:
                    idx = pat.stop_ids.index(sid)
                except ValueError:
                    continue
                if pid not in q_patterns or idx < q_patterns[pid]:
                    q_patterns[pid] = idx

        next_marked: set[str] = set()

        for pid, start_idx in q_patterns.items():
            pat = network.patterns[pid]
            if not pat.trips:
                continue
            active_trip: TripSchedule | None = None
            board_stop: str | None = None
            board_sec: int = 0

            for i in range(start_idx, len(pat.stop_ids)):
                sid = pat.stop_ids[i]
                # 1. If we are already on a trip, try improving arrival at sid
                if active_trip is not None:
                    arr_sec = active_trip.arrivals[i]
                    if arr_sec < best_arr[sid] and arr_sec < labels[k][sid].arrival_sec:
                        labels[k][sid] = _Label(
                            arrival_sec=arr_sec,
                            prev_stop=board_stop,
                            trip=active_trip,
                            board_stop=board_stop,
                            board_sec=board_sec,
                        )
                        best_arr[sid] = arr_sec
                        next_marked.add(sid)

                # 2. Can we board an earlier (or first) trip at sid from round k-1?
                if sid in labels[k - 1]:
                    prev_arr = labels[k - 1][sid].arrival_sec
                    ready_sec = prev_arr if k == 1 else prev_arr + min_transfer_sec
                    if active_trip is None or ready_sec <= active_trip.departures[i]:
                        # Find earliest trip in pat departing >= ready_sec at index i
                        chosen: TripSchedule | None = None
                        max_dep = (dep_sec if k == 1 else ready_sec) + dep_window_sec
                        for t in pat.trips:
                            if ready_sec <= t.departures[i] <= max_dep:
                                chosen = t
                                break
                        if chosen is not None and (active_trip is None or chosen.departures[i] < active_trip.departures[i]):
                            active_trip = chosen
                            board_stop = sid
                            board_sec = chosen.departures[i]

        # Footpath transfers from newly marked stops
        transfer_marked: set[str] = set()
        for sid in next_marked:
            arr_at_sid = labels[k][sid].arrival_sec
            for other_sid, walk_dist_m in network.transfers.get(sid, ()):
                walk_sec = max(60, int(walk_dist_m / walk_speed_mps))
                new_arr = arr_at_sid + walk_sec
                if new_arr < best_arr[other_sid] and new_arr < labels[k][other_sid].arrival_sec:
                    labels[k][other_sid] = _Label(
                        arrival_sec=new_arr,
                        prev_stop=sid,
                        board_sec=arr_at_sid,
                        is_transfer_walk=True,
                        walk_dist_m=walk_dist_m,
                    )
                    best_arr[other_sid] = new_arr
                    transfer_marked.add(other_sid)

        all_k_stops = next_marked | transfer_marked
        for esid, (_, ewalk_sec) in dest_egress.items():
            if esid in labels[k]:
                total_arr = labels[k][esid].arrival_sec + ewalk_sec
                steps = _reconstruct_legs(esid, k, labels, network)
                if steps:
                    candidates.append((total_arr, k - 1, esid, steps))

        marked_stops = all_k_stops
        if not marked_stops:
            break

    return candidates


async def find_transit_journeys(
    origin: LatLng,
    dest: LatLng,
    dep_sec: int,
    network: TransitNetwork,
    max_walk_m: float | None = None,
) -> tuple[list[JourneyOption], bool]:
    """Return (candidate JourneyOptions, walk_only_recommended)."""
    cfg = load_config()
    walk_only_limit = max_walk_m if max_walk_m is not None else float(cfg["walking"]["walk_only_max_meters"])
    max_access_m = float(cfg["walking"]["max_access_walk_meters"])
    walk_speed_mps = float(cfg["walking"]["fallback_speed_kmh"]) * 1000.0 / 3600.0
    min_transfer_sec = int(cfg["transit"]["min_transfer_minutes"]) * 60
    dep_window_sec = int(cfg["transit"]["departure_window_minutes"]) * 60
    max_transfers = int(cfg["transit"]["max_transfers"])

    journeys: list[JourneyOption] = []
    walk_only_recommended = False

    # 1. Check direct walking feasibility
    walk_dist_m, walk_dur_min, walk_geom, walk_is_fb = await get_osrm_route(
        origin.lat, origin.lon, dest.lat, dest.lon, profile="foot"
    )
    if walk_dist_m <= walk_only_limit:
        walk_only_recommended = True
        journeys.append(
            JourneyOption(
                id="walk-only",
                category="walk",
                summary=f"Walk directly ({round(walk_dist_m)} m)",
                total_fare_inr=0.0,
                fare_label="official fare",
                total_time_min=round(walk_dur_min, 1),
                time_label="estimated",
                transfers=0,
                walking_distance_m=round(walk_dist_m, 1),
                legs=[
                    RouteLeg(
                        mode="walk",
                        from_name=origin.name or "Origin",
                        to_name=dest.name or "Destination",
                        from_lat=origin.lat,
                        from_lon=origin.lon,
                        to_lat=dest.lat,
                        to_lon=dest.lon,
                        duration_min=round(walk_dur_min, 1),
                        distance_m=round(walk_dist_m, 1),
                        fare_inr=0.0,
                        fare_label="official fare",
                        time_label="estimated",
                        geometry=walk_geom,
                    )
                ],
            )
        )

    # 2. Nearby origin and destination stops
    o_stops = network.find_nearby_stops(origin.lat, origin.lon, radius_m=max_access_m, limit=25)
    d_stops = network.find_nearby_stops(dest.lat, dest.lon, radius_m=max_access_m, limit=25)
    if not o_stops or not d_stops:
        return journeys, walk_only_recommended

    origin_access = [(s.stop_id, dist_m, max(30, int(dist_m / walk_speed_mps))) for s, dist_m in o_stops]
    dest_egress = {s.stop_id: (dist_m, max(30, int(dist_m / walk_speed_mps))) for s, dist_m in d_stops}

    # 3. Run RAPTOR passes:
    #    Pass A: Full multimodal (Metro + Bus)
    #    Pass B: Bus-only (ensures cheaper PMPML option isn't pruned by a pricier Metro combo)
    #    Pass C: Metro-only (ensures clean Metro option if Bus+Walk was slightly faster)
    raw_candidates: list[tuple[int, int, str, list[dict]]] = []
    for allowed in (None, {"bus"}, {"metro"}):
        raw_candidates.extend(
            _run_raptor_pass(
                network=network,
                origin_access=origin_access,
                dest_egress=dest_egress,
                dep_sec=dep_sec,
                max_transfers=max_transfers,
                min_transfer_sec=min_transfer_sec,
                dep_window_sec=dep_window_sec,
                walk_speed_mps=walk_speed_mps,
                allowed_modes=allowed,
            )
        )

    # Deduplicate by transit trip sequence
    seen_signatures: set[tuple[str, ...]] = set()
    unique_candidates: list[tuple[int, int, str, list[dict]]] = []
    for cand in sorted(raw_candidates, key=lambda x: (x[0], x[1])):
        sig = tuple(
            f"{s['trip'].route_id}:{s['from_stop']}->{s['to_stop']}"
            for s in cand[3]
            if s["type"] == "transit"
        )
        if sig and sig not in seen_signatures:
            seen_signatures.add(sig)
            unique_candidates.append(cand)

    # Convert top 8 unique candidates into full JourneyOption objects with OSRM access/egress walks
    access_map = {sid: dist_m for sid, dist_m, _ in origin_access}

    for idx, (total_arr_sec, _transfers_hint, esid, steps) in enumerate(unique_candidates[:8]):
        legs: list[RouteLeg] = []
        total_fare = 0.0
        total_walk_m = 0.0
        has_estimated_fare = False

        # Access walk
        first_transit = next((s for s in steps if s["type"] == "transit"), None)
        if first_transit is None:
            continue
        first_stop = network.stops[first_transit["from_stop"]]
        acc_dist_m = access_map.get(first_stop.stop_id, haversine_m(origin.lat, origin.lon, first_stop.lat, first_stop.lon))
        if acc_dist_m > 30:
            w_dist, w_min, w_geom, _ = await get_osrm_route(
                origin.lat, origin.lon, first_stop.lat, first_stop.lon, profile="foot"
            )
            total_walk_m += w_dist
            legs.append(
                RouteLeg(
                    mode="walk",
                    from_name=origin.name or "Origin",
                    to_name=first_stop.name,
                    from_lat=origin.lat,
                    from_lon=origin.lon,
                    to_lat=first_stop.lat,
                    to_lon=first_stop.lon,
                    duration_min=round(w_min, 1),
                    distance_m=round(w_dist, 1),
                    fare_inr=0.0,
                    fare_label="official fare",
                    time_label="estimated",
                    geometry=w_geom,
                )
            )

        # Transit & transfer-walk legs
        transit_count = 0
        for st in steps:
            if st["type"] == "transfer_walk":
                s1 = network.stops[st["from_stop"]]
                s2 = network.stops[st["to_stop"]]
                d_m = st["dist_m"]
                dur_m = max(1.0, (st["arr_sec"] - st["dep_sec"]) / 60.0)
                total_walk_m += d_m
                legs.append(
                    RouteLeg(
                        mode="walk",
                        from_name=s1.name,
                        to_name=s2.name,
                        from_lat=s1.lat,
                        from_lon=s1.lon,
                        to_lat=s2.lat,
                        to_lon=s2.lon,
                        duration_min=round(dur_m, 1),
                        distance_m=round(d_m, 1),
                        fare_inr=0.0,
                        fare_label="official fare",
                        time_label="estimated",
                        geometry=[[s1.lat, s1.lon], [s2.lat, s2.lon]],
                    )
                )
            elif st["type"] == "transit":
                transit_count += 1
                trip: TripSchedule = st["trip"]
                route = network.routes[trip.route_id]
                s1 = network.stops[st["from_stop"]]
                s2 = network.stops[st["to_stop"]]
                i1 = trip.stop_ids.index(s1.stop_id)
                i2 = trip.stop_ids.index(s2.stop_id)
                seg_stops = [network.stops[sid] for sid in trip.stop_ids[i1 : i2 + 1]]
                geom = [[s.lat, s.lon] for s in seg_stops]
                seg_dist_m = sum(
                    haversine_m(seg_stops[j].lat, seg_stops[j].lon, seg_stops[j + 1].lat, seg_stops[j + 1].lon)
                    for j in range(len(seg_stops) - 1)
                )
                seg_dist_km = max(0.5, (seg_dist_m * 1.2) / 1000.0)
                if route.mode == "metro":
                    fare = lookup_metro_fare(s1.raw_id, s2.raw_id, seg_dist_km, network, route.route_id)
                else:
                    fare = lookup_pmpml_fare(seg_dist_km)
                total_fare += fare
                dur_m = max(1.0, (st["arr_sec"] - st["dep_sec"]) / 60.0)
                legs.append(
                    RouteLeg(
                        mode=route.mode,
                        from_name=s1.name,
                        to_name=s2.name,
                        from_lat=s1.lat,
                        from_lon=s1.lon,
                        to_lat=s2.lat,
                        to_lon=s2.lon,
                        duration_min=round(dur_m, 1),
                        distance_m=round(seg_dist_m, 1),
                        fare_inr=fare,
                        fare_label="official fare",
                        time_label="scheduled time",
                        route_short_name=route.short_name or route.long_name,
                        route_long_name=route.long_name,
                        route_color=route.color,
                        departure_time=format_sec_to_hhmm(st["dep_sec"]),
                        arrival_time=format_sec_to_hhmm(st["arr_sec"]),
                        num_stops=max(1, i2 - i1),
                        geometry=geom,
                    )
                )

        # Egress walk
        last_stop = network.stops[esid]
        eg_dist_m = dest_egress[esid][0]
        if eg_dist_m > 30:
            w_dist, w_min, w_geom, _ = await get_osrm_route(
                last_stop.lat, last_stop.lon, dest.lat, dest.lon, profile="foot"
            )
            total_walk_m += w_dist
            legs.append(
                RouteLeg(
                    mode="walk",
                    from_name=last_stop.name,
                    to_name=dest.name or "Destination",
                    from_lat=last_stop.lat,
                    from_lon=last_stop.lon,
                    to_lat=dest.lat,
                    to_lon=dest.lon,
                    duration_min=round(w_min, 1),
                    distance_m=round(w_dist, 1),
                    fare_inr=0.0,
                    fare_label="official fare",
                    time_label="estimated",
                    geometry=w_geom,
                )
            )

        total_time_min = round(sum(l.duration_min for l in legs), 1)
        # Include initial wait time if significant, capped nicely in total_arr_sec - dep_sec
        scheduled_span_min = round(max(total_time_min, (total_arr_sec - dep_sec) / 60.0), 1)
        transit_labels = [
            f"{'Metro ' if l.mode == 'metro' else 'Bus '}{l.route_short_name or l.route_long_name}"
            for l in legs
            if l.mode in ("metro", "bus")
        ]
        summary = " → ".join(transit_labels) if transit_labels else "Transit"
        journeys.append(
            JourneyOption(
                id=f"transit-{idx + 1}",
                category="alternative",
                summary=summary,
                total_fare_inr=round(total_fare, 2),
                fare_label="estimated" if has_estimated_fare else "official fare",
                total_time_min=scheduled_span_min,
                time_label="scheduled time",
                transfers=max(0, transit_count - 1),
                walking_distance_m=round(total_walk_m, 1),
                legs=legs,
            )
        )

    return journeys, walk_only_recommended
