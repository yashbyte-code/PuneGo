"""Unit tests for PuneGo ranking and fare estimation."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.fares import estimate_ride_options, lookup_pmpml_fare
from app.models import JourneyOption, LatLng, RouteLeg
from app.ranking import rank_journeys


def _make_journey(jid: str, fare: float, time_min: float, transfers: int, walk_m: float) -> JourneyOption:
    return JourneyOption(
        id=jid,
        category="alternative",
        summary=jid,
        total_fare_inr=fare,
        fare_label="official fare",
        total_time_min=time_min,
        time_label="scheduled time",
        transfers=transfers,
        walking_distance_m=walk_m,
        legs=[
            RouteLeg(
                mode="bus",
                from_name="A",
                to_name="B",
                from_lat=18.52,
                from_lon=73.85,
                to_lat=18.53,
                to_lon=73.86,
                duration_min=time_min,
                distance_m=5000,
                fare_inr=fare,
                fare_label="official fare",
                time_label="scheduled time",
            )
        ],
    )


def test_rank_journeys_selects_cheapest_fastest_balanced():
    cheap = _make_journey("cheap-bus", fare=15, time_min=60, transfers=1, walk_m=700)
    fast = _make_journey("fast-metro", fare=45, time_min=22, transfers=1, walk_m=500)
    bal = _make_journey("balanced-combo", fare=25, time_min=30, transfers=0, walk_m=200)

    cheapest, fastest, balanced, scored = rank_journeys([cheap, fast, bal])
    assert cheapest is not None and cheapest.id == "cheap-bus"
    assert fastest is not None and fastest.id == "fast-metro"
    assert balanced is not None and balanced.id == "balanced-combo"
    assert len(scored) == 3


def test_rank_journeys_respects_custom_weights():
    cheap = _make_journey("cheap-bus", fare=10, time_min=65, transfers=1, walk_m=600)
    fast = _make_journey("fast-metro", fare=50, time_min=20, transfers=0, walk_m=200)

    # Heavy cost weight -> balanced should pick cheap-bus
    _, _, bal_cost, _ = rank_journeys([cheap, fast], weights={"cost": 0.9, "time": 0.1, "transfers": 0.0, "walking_distance": 0.0})
    assert bal_cost is not None and bal_cost.id == "cheap-bus"

    # Heavy time weight -> balanced should pick fast-metro
    _, _, bal_time, _ = rank_journeys([cheap, fast], weights={"cost": 0.1, "time": 0.9, "transfers": 0.0, "walking_distance": 0.0})
    assert bal_time is not None and bal_time.id == "fast-metro"


def test_pmpml_fare_slabs():
    assert lookup_pmpml_fare(3.0) == 10.0
    assert lookup_pmpml_fare(8.0) == 20.0
    assert lookup_pmpml_fare(14.0) == 30.0


def test_ride_estimates_are_labeled_estimated():
    origin = LatLng(lat=18.5018, lon=73.8636, name="Swargate")
    dest = LatLng(lat=18.5913, lon=73.7389, name="Hinjewadi")
    rides = estimate_ride_options(origin, dest, distance_km=16.0, duration_min=42.0, departure_hour=9)
    assert len(rides) >= 5
    for r in rides:
        assert r.fare_label == "estimated"
        assert r.time_label == "estimated"
        assert r.estimated_fare_max_inr >= r.estimated_fare_min_inr > 0
        assert r.deep_link
