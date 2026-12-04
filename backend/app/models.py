"""Pydantic data models for PuneGo API requests and responses."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

DataQualityLabel = Literal["official fare", "scheduled time", "estimated"]
LegMode = Literal["walk", "metro", "bus", "ride"]


class LatLng(BaseModel):
    lat: float
    lon: float
    name: str | None = None


class RouteLeg(BaseModel):
    mode: LegMode
    from_name: str
    to_name: str
    from_lat: float
    from_lon: float
    to_lat: float
    to_lon: float
    duration_min: float
    distance_m: float
    fare_inr: float = 0.0
    fare_label: DataQualityLabel = "estimated"
    time_label: DataQualityLabel = "estimated"
    route_short_name: str | None = None
    route_long_name: str | None = None
    route_color: str | None = None
    departure_time: str | None = None
    arrival_time: str | None = None
    num_stops: int = 0
    geometry: list[list[float]] = Field(default_factory=list, description="List of [lat, lon] points")


class JourneyOption(BaseModel):
    id: str
    category: Literal["cheapest", "fastest", "balanced", "walk", "alternative"]
    summary: str
    total_fare_inr: float
    fare_label: DataQualityLabel
    total_time_min: float
    time_label: DataQualityLabel
    transfers: int
    walking_distance_m: float
    balanced_score: float = 0.0
    legs: list[RouteLeg]


class RideOption(BaseModel):
    provider: str
    label: str
    estimated_fare_min_inr: float
    estimated_fare_max_inr: float
    estimated_time_min: float
    distance_km: float
    fare_label: Literal["estimated"] = "estimated"
    time_label: Literal["estimated"] = "estimated"
    deep_link: str
    web_link: str


class GeocodeResult(BaseModel):
    name: str
    display_name: str
    lat: float
    lon: float
    source: str


class PlanResponse(BaseModel):
    origin: LatLng
    destination: LatLng
    departure_time: str
    walk_only_recommended: bool = False
    public_transit_available: bool = True
    cheapest: JourneyOption | None = None
    fastest: JourneyOption | None = None
    balanced: JourneyOption | None = None
    all_transit_options: list[JourneyOption] = Field(default_factory=list)
    ride_options: list[RideOption] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    ai_enabled: bool = False


class ParseQueryRequest(BaseModel):
    query: str


class ParseQueryResponse(BaseModel):
    from_text: str | None = None
    to_text: str | None = None
    departure_time: str | None = None
    preference: Literal["cheapest", "fastest", "balanced"] | None = None
    raw_query: str


class ExplainRequest(BaseModel):
    journey: JourneyOption
    preference: str = "balanced"


class ExplainResponse(BaseModel):
    explanation: str
    ai_generated: bool
