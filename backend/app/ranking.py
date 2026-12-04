"""Ranking module for Cheapest, Fastest, and Balanced journey recommendations."""

from __future__ import annotations

from app.config import load_config
from app.models import JourneyOption, LatLng, RideOption, RouteLeg


def _normalize(val: float, min_val: float, max_val: float) -> float:
    if max_val <= min_val:
        return 0.0
    return (val - min_val) / (max_val - min_val)


def ride_to_journey(ride: RideOption, origin: LatLng, dest: LatLng, geometry: list[list[float]]) -> JourneyOption:
    """Convert an estimated RideOption into a JourneyOption when transit is unavailable or for comparison."""
    mid_fare = round((ride.estimated_fare_min_inr + ride.estimated_fare_max_inr) / 2.0, 2)
    return JourneyOption(
        id=f"ride-{ride.provider}",
        category="alternative",
        summary=f"{ride.label} (₹{int(ride.estimated_fare_min_inr)}–₹{int(ride.estimated_fare_max_inr)})",
        total_fare_inr=mid_fare,
        fare_label="estimated",
        total_time_min=ride.estimated_time_min,
        time_label="estimated",
        transfers=0,
        walking_distance_m=0.0,
        legs=[
            RouteLeg(
                mode="ride",
                from_name=origin.name or "Origin",
                to_name=dest.name or "Destination",
                from_lat=origin.lat,
                from_lon=origin.lon,
                to_lat=dest.lat,
                to_lon=dest.lon,
                duration_min=ride.estimated_time_min,
                distance_m=round(ride.distance_km * 1000.0, 1),
                fare_inr=mid_fare,
                fare_label="estimated",
                time_label="estimated",
                route_short_name=ride.label,
                route_long_name=f"Estimated ₹{int(ride.estimated_fare_min_inr)}–₹{int(ride.estimated_fare_max_inr)}",
                route_color="#0f766e",
                geometry=geometry,
            )
        ],
    )


def rank_journeys(
    candidates: list[JourneyOption],
    weights: dict[str, float] | None = None,
) -> tuple[JourneyOption | None, JourneyOption | None, JourneyOption | None, list[JourneyOption]]:
    """Score candidates and return (cheapest, fastest, balanced, scored_candidates)."""
    if not candidates:
        return None, None, None, []

    cfg_weights = dict(load_config()["ranking"]["balanced_weights"])
    if weights:
        for k in ("cost", "time", "transfers", "walking_distance"):
            if k in weights and weights[k] >= 0:
                cfg_weights[k] = float(weights[k])

    total_w = sum(cfg_weights.values())
    if total_w <= 0:
        cfg_weights = {"cost": 0.35, "time": 0.35, "transfers": 0.15, "walking_distance": 0.15}
        total_w = 1.0
    w = {k: v / total_w for k, v in cfg_weights.items()}

    min_cost = min(c.total_fare_inr for c in candidates)
    max_cost = max(c.total_fare_inr for c in candidates)
    min_time = min(c.total_time_min for c in candidates)
    max_time = max(c.total_time_min for c in candidates)
    min_tr = min(c.transfers for c in candidates)
    max_tr = max(c.transfers for c in candidates)
    min_walk = min(c.walking_distance_m for c in candidates)
    max_walk = max(c.walking_distance_m for c in candidates)

    scored: list[JourneyOption] = []
    for c in candidates:
        score = (
            w["cost"] * _normalize(c.total_fare_inr, min_cost, max_cost)
            + w["time"] * _normalize(c.total_time_min, min_time, max_time)
            + w["transfers"] * _normalize(float(c.transfers), float(min_tr), float(max_tr))
            + w["walking_distance"] * _normalize(c.walking_distance_m, min_walk, max_walk)
        )
        scored.append(c.model_copy(update={"balanced_score": round(score, 4)}))

    cheapest = min(scored, key=lambda c: (c.total_fare_inr, c.total_time_min, c.transfers))
    fastest = min(scored, key=lambda c: (c.total_time_min, c.total_fare_inr, c.transfers))
    balanced = min(scored, key=lambda c: (c.balanced_score, c.total_time_min))

    cheapest = cheapest.model_copy(update={"category": "cheapest"})
    fastest = fastest.model_copy(update={"category": "fastest"})
    balanced = balanced.model_copy(update={"category": "balanced"})

    return cheapest, fastest, balanced, scored
