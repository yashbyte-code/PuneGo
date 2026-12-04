"""Official transit fare lookup and ride-hailing fare estimator for Pune."""

from __future__ import annotations

from urllib.parse import quote

from app.config import load_config
from app.gtfs_loader import TransitNetwork
from app.models import LatLng, RideOption


def lookup_metro_fare(
    origin_raw_stop_id: str,
    dest_raw_stop_id: str,
    distance_km: float,
    network: TransitNetwork,
    route_id: str = "",
) -> float:
    """Return official Pune Metro fare (INR) from GTFS fare_rules, falling back to config slabs."""
    od_fare = network.metro_od_fares.get((origin_raw_stop_id, dest_raw_stop_id))
    if od_fare is not None:
        return od_fare

    cfg = load_config()
    if "pink" in route_id.lower() or "3" in route_id:
        slabs = cfg["metro_fares"]["puneri_metro_line3"]["slabs"]
    else:
        slabs = cfg["metro_fares"]["maha_metro"]["slabs"]

    for slab in slabs:
        if distance_km <= float(slab["max_km"]):
            return float(slab["fare"])
    return float(slabs[-1]["fare"])


def lookup_pmpml_fare(distance_km: float) -> float:
    """Return official PMPML stage/distance-based ordinary bus fare (INR)."""
    cfg = load_config()
    slabs = cfg["pmpml_fares"]["slabs"]
    for slab in slabs:
        if distance_km <= float(slab["max_km"]):
            return float(slab["fare"])
    return float(slabs[-1]["fare"])


def _is_peak_hour(hour: int, cfg: dict) -> bool:
    for window in cfg["ride_estimates"]["peak_hours"]:
        if int(window["start"]) <= hour < int(window["end"]):
            return True
    return False


def _is_night_hour(hour: int, rta_cfg: dict) -> bool:
    start = int(rta_cfg["night_start_hour"])
    end = int(rta_cfg["night_end_hour"])
    return start <= hour < end


def _build_deep_links(provider: str, origin: LatLng, dest: LatLng) -> tuple[str, str]:
    """Build prefilled deep link + web fallback for Uber, Ola, Rapido, and Auto."""
    o_lat, o_lon = origin.lat, origin.lon
    d_lat, d_lon = dest.lat, dest.lon
    o_name = quote(origin.name or "Pickup")
    d_name = quote(dest.name or "Drop")

    if provider.startswith("uber"):
        deep = (
            f"uber://?action=setPickup"
            f"&pickup[latitude]={o_lat}&pickup[longitude]={o_lon}&pickup[nickname]={o_name}"
            f"&dropoff[latitude]={d_lat}&dropoff[longitude]={d_lon}&dropoff[nickname]={d_name}"
        )
        web = (
            f"https://m.uber.com/ul/?action=setPickup"
            f"&pickup[latitude]={o_lat}&pickup[longitude]={o_lon}"
            f"&dropoff[latitude]={d_lat}&dropoff[longitude]={d_lon}"
        )
        return deep, web

    if provider.startswith("ola"):
        deep = (
            f"olacabs://app/launch?lat={o_lat}&lng={o_lon}"
            f"&drop_lat={d_lat}&drop_lng={d_lon}&landing_page=bk"
        )
        web = f"https://book.olacabs.com/?lat={o_lat}&lng={o_lon}&drop_lat={d_lat}&drop_lng={d_lon}"
        return deep, web

    if provider.startswith("rapido"):
        deep = f"rapido://?pickup_lat={o_lat}&pickup_lng={o_lon}&drop_lat={d_lat}&drop_lng={d_lon}"
        web = "https://www.rapido.bike/"
        return deep, web

    # Auto-rickshaw (street hail / Google Maps directions fallback)
    deep = f"https://www.google.com/maps/dir/?api=1&origin={o_lat},{o_lon}&destination={d_lat},{d_lon}&travelmode=driving"
    return deep, deep


def estimate_ride_options(
    origin: LatLng,
    dest: LatLng,
    distance_km: float,
    duration_min: float,
    departure_hour: int,
) -> list[RideOption]:
    """Compute ESTIMATED ride fares for Auto, Rapido, Uber, and Ola using config/punego.yaml."""
    cfg = load_config()
    rides_cfg = cfg["ride_estimates"]
    peak = _is_peak_hour(departure_hour, cfg)
    options: list[RideOption] = []

    # 1. Pune RTA Meter Auto
    rta = rides_cfg["auto_rta"]
    extra_km = max(0.0, distance_km - float(rta["base_km"]))
    meter_fare = float(rta["base_fare"]) + extra_km * float(rta["per_km"])
    if _is_night_hour(departure_hour, rta):
        meter_fare *= float(rta["night_multiplier"])
    deep, web = _build_deep_links("auto_rta", origin, dest)
    options.append(
        RideOption(
            provider="auto_rta",
            label=rta["label"],
            estimated_fare_min_inr=round(meter_fare * 0.95),
            estimated_fare_max_inr=round(meter_fare * 1.15),
            estimated_time_min=round(duration_min, 1),
            distance_km=round(distance_km, 2),
            deep_link=deep,
            web_link=web,
        )
    )

    # 2. App-based rides (Rapido Bike, Uber Auto, Ola Auto, Uber Go, Ola Mini)
    for key in ("rapido_bike", "uber_auto", "ola_auto", "uber_go", "ola_mini"):
        rc = rides_cfg[key]
        extra_km = max(0.0, distance_km - float(rc["base_km"]))
        base_est = float(rc["base_fare"]) + extra_km * float(rc["per_km"]) + duration_min * float(rc["per_min"])
        base_est = max(base_est, float(rc["min_fare"]))
        surge = float(rc["surge_peak_multiplier"]) if peak else 1.0
        low = round(base_est * 0.92)
        high = round(base_est * surge * 1.12)
        # Bikes are faster in Pune traffic
        est_time = round(duration_min * (0.82 if "bike" in key else 1.0), 1)
        deep, web = _build_deep_links(key, origin, dest)
        options.append(
            RideOption(
                provider=key,
                label=rc["label"],
                estimated_fare_min_inr=low,
                estimated_fare_max_inr=max(high, low + 5),
                estimated_time_min=max(est_time, 3.0),
                distance_km=round(distance_km, 2),
                deep_link=deep,
                web_link=web,
            )
        )

    options.sort(key=lambda o: o.estimated_fare_min_inr)
    return options
