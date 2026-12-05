"""FastAPI application for PuneGo unified commute planner."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_gemini_api_key, get_router_backend, load_config
from app.fares import estimate_ride_options
from app.gemini_assistant import explain_journey, parse_natural_query
from app.geocoding import geocode_pune
from app.gtfs_loader import TransitNetwork, get_transit_network
from app.models import (
    ExplainRequest,
    ExplainResponse,
    GeocodeResult,
    LatLng,
    ParseQueryRequest,
    ParseQueryResponse,
    PlanResponse,
)
from app.osrm import get_osrm_route
from app.ranking import rank_journeys, ride_to_journey
from app.raptor import find_transit_journeys

app = FastAPI(
    title="PuneGo API",
    version="0.1.0",
    description="Unified commute planner for Pune",
    telemetry={"tracing": False, "metrics": False, "logs": False},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_router = APIRouter()


def _get_network() -> TransitNetwork:
    return get_transit_network()


def _parse_departure(time_str: str | None) -> tuple[str, int, int]:
    """Parse HH:MM (or default current time) into (HH:MM, seconds_since_midnight, hour)."""
    if time_str and ":" in time_str:
        parts = time_str.strip().split(":")
        try:
            h = max(0, min(23, int(parts[0])))
            m = max(0, min(59, int(parts[1][:2])))
            return f"{h:02d}:{m:02d}", h * 3600 + m * 60, h
        except ValueError:
            pass
    now = datetime.now()
    return now.strftime("%H:%M"), now.hour * 3600 + now.minute * 60, now.hour


async def _resolve_endpoint(val: str, network: TransitNetwork) -> LatLng:
    """Resolve 'lat,lon' or place text into LatLng."""
    raw = val.strip()
    if "," in raw:
        parts = raw.split(",", 1)
        try:
            return LatLng(lat=float(parts[0]), lon=float(parts[1]), name=raw)
        except ValueError:
            pass
    matches = await geocode_pune(raw, network=network, limit=1)
    if not matches:
        raise HTTPException(status_code=404, detail=f"Could not locate '{val}' in Pune")
    m0 = matches[0]
    return LatLng(lat=m0.lat, lon=m0.lon, name=m0.name)


@api_router.get("/health")
def health() -> dict:
    net = _get_network()
    return {
        "status": "ok",
        "router_backend": get_router_backend(),
        "stops_loaded": len(net.stops),
        "routes_loaded": len(net.routes),
        "ai_enabled": get_gemini_api_key() is not None,
    }


@api_router.get("/config")
def public_config() -> dict:
    """Expose non-secret routing/fare/weight assumptions to the UI."""
    cfg = load_config()
    return {
        "city": cfg["city"]["name"],
        "walking": cfg["walking"],
        "ranking": cfg["ranking"],
        "ai_enabled": get_gemini_api_key() is not None,
    }


@api_router.get("/geocode", response_model=list[GeocodeResult])
async def geocode(q: str = Query(..., min_length=2)) -> list[GeocodeResult]:
    net = _get_network()
    return await geocode_pune(q, network=net, limit=6)


@api_router.get("/plan", response_model=PlanResponse)
async def plan(
    from_loc: str = Query(..., alias="from", description="Origin name or 'lat,lon'"),
    to_loc: str = Query(..., alias="to", description="Destination name or 'lat,lon'"),
    time: str | None = Query(None, description="Departure time HH:MM (24h)"),
    max_walk_m: float | None = Query(None, ge=100, le=5000),
    w_cost: float | None = Query(None, ge=0.0, le=1.0),
    w_time: float | None = Query(None, ge=0.0, le=1.0),
    w_transfers: float | None = Query(None, ge=0.0, le=1.0),
    w_walk: float | None = Query(None, ge=0.0, le=1.0),
) -> PlanResponse:
    net = _get_network()
    origin = await _resolve_endpoint(from_loc, net)
    dest = await _resolve_endpoint(to_loc, net)
    dep_hhmm, dep_sec, dep_hour = _parse_departure(time)

    # 1. Transit & walking candidates via RAPTOR
    transit_candidates, walk_only = await find_transit_journeys(
        origin=origin,
        dest=dest,
        dep_sec=dep_sec,
        network=net,
        max_walk_m=max_walk_m,
    )

    # 2. Road distance/time for Ride Estimates (Uber/Ola/Rapido/Auto)
    road_dist_m, road_dur_min, road_geom, _ = await get_osrm_route(
        origin.lat, origin.lon, dest.lat, dest.lon, profile="driving"
    )
    ride_options = estimate_ride_options(
        origin=origin,
        dest=dest,
        distance_km=road_dist_m / 1000.0,
        duration_min=road_dur_min,
        departure_hour=dep_hour,
    )

    notes: list[str] = []
    public_transit_available = any(
        any(l.mode in ("metro", "bus") for l in j.legs) for j in transit_candidates
    )

    candidates_for_ranking = list(transit_candidates)
    if not public_transit_available and not walk_only:
        notes.append("No direct or connecting public transit found for this time/corridor; showing estimated ride options.")
        for r in ride_options[:3]:
            candidates_for_ranking.append(ride_to_journey(r, origin, dest, road_geom))
    elif not public_transit_available and walk_only:
        notes.append("Destination is within walking distance.")

    weights = {}
    if w_cost is not None:
        weights["cost"] = w_cost
    if w_time is not None:
        weights["time"] = w_time
    if w_transfers is not None:
        weights["transfers"] = w_transfers
    if w_walk is not None:
        weights["walking_distance"] = w_walk

    cheapest, fastest, balanced, scored = rank_journeys(candidates_for_ranking, weights=weights or None)

    return PlanResponse(
        origin=origin,
        destination=dest,
        departure_time=dep_hhmm,
        walk_only_recommended=walk_only,
        public_transit_available=public_transit_available,
        cheapest=cheapest,
        fastest=fastest,
        balanced=balanced,
        all_transit_options=scored,
        ride_options=ride_options,
        notes=notes,
        ai_enabled=get_gemini_api_key() is not None,
    )


@api_router.post("/parse-query", response_model=ParseQueryResponse)
async def parse_query(req: ParseQueryRequest) -> ParseQueryResponse:
    return await parse_natural_query(req.query)


@api_router.post("/explain", response_model=ExplainResponse)
async def explain(req: ExplainRequest) -> ExplainResponse:
    text, ai_generated = await explain_journey(req.journey, req.preference)
    return ExplainResponse(explanation=text, ai_generated=ai_generated)


app.include_router(api_router)
app.include_router(api_router, prefix="/api")

_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
