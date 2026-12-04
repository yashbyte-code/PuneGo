"""20 real Pune acceptance trips covering walk, metro, bus, bus+metro+walk, and ride fallback."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

ACCEPTANCE_TRIPS = [
    # 1. Walk-only
    ("Deccan Gymkhana", "Chhatrapati Sambhaji Udyan", "09:00", "walk"),
    ("18.5158,73.8415", "18.5175,73.8430", "10:00", "walk"),
    # 2. Metro-only (Purple, Aqua, Pink, and Metro+Metro interchange)
    ("PCMC Bhavan", "Swargate", "09:00", "metro"),
    ("Vanaz", "Ramwadi", "09:15", "metro"),
    ("Pune Railway Station", "Vanaz", "10:00", "metro"),
    ("Hinjawadi Phase I", "District Court", "09:30", "metro"),
    ("Hinjawadi Phase II Circle I", "Swargate", "09:30", "metro"),
    ("Kalyani Nagar", "Shivaji Nagar", "18:00", "metro"),
    ("Anand Nagar", "Pune Railway Station", "08:30", "metro"),
    ("PCMC Bhavan", "Pune Railway Station", "11:00", "metro"),
    # 3 & 4. Bus-only & Bus + Metro + Walking corridors
    ("Swargate", "Hinjawadi Phase I", "09:00", "transit"),
    ("Hadapsar", "Kothrud", "09:00", "transit"),
    ("Katraj", "Shivajinagar", "08:30", "transit"),
    ("Viman Nagar", "Deccan Gymkhana", "10:00", "transit"),
    ("Wakad", "Pune Railway Station", "09:00", "transit"),
    ("Aundh", "Swargate", "17:30", "transit"),
    ("Nigdi", "Kothrud", "09:00", "transit"),
    ("Yerawada", "Baner", "18:00", "transit"),
    # 5. Public transport unavailable (outer corridors / off-network) -> rides shown
    ("18.6500,73.6800", "18.4200,73.9800", "09:00", "ride"),
    ("18.4100,73.7200", "18.6500,73.9800", "02:30", "ride"),
]


@pytest.mark.parametrize("origin,dest,dep_time,expected_kind", ACCEPTANCE_TRIPS)
def test_pune_acceptance_trip(origin: str, dest: str, dep_time: str, expected_kind: str):
    resp = client.get("/plan", params={"from": origin, "to": dest, "time": dep_time})
    assert resp.status_code == 200, f"Failed for {origin} -> {dest} at {dep_time}: {resp.text}"
    data = resp.json()

    assert data["cheapest"] is not None
    assert data["fastest"] is not None
    assert data["balanced"] is not None
    assert len(data["ride_options"]) >= 5

    if expected_kind == "walk":
        assert data["walk_only_recommended"] is True
        assert data["cheapest"]["total_fare_inr"] == 0.0
    elif expected_kind == "metro":
        assert data["public_transit_available"] is True
        modes = {l["mode"] for opt in (data["fastest"], data["balanced"]) for l in opt["legs"]}
        assert "metro" in modes
    elif expected_kind == "transit":
        assert data["public_transit_available"] is True
    elif expected_kind == "ride":
        assert data["public_transit_available"] is False
        assert data["cheapest"]["fare_label"] == "estimated"
