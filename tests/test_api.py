"""Integration tests for PuneGo FastAPI endpoints."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["stops_loaded"] > 7000
    assert data["routes_loaded"] > 600


def test_plan_pcmc_to_swargate_metro():
    resp = client.get("/plan", params={"from": "PCMC Bhavan", "to": "Swargate", "time": "09:00"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["public_transit_available"] is True
    assert data["fastest"] is not None
    assert data["cheapest"] is not None
    assert data["balanced"] is not None
    assert len(data["ride_options"]) >= 5


def test_plan_walk_only():
    # Two very close coordinates (~300m apart near Deccan)
    resp = client.get("/plan", params={"from": "18.5158,73.8415", "to": "18.5175,73.8430", "time": "10:00"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["walk_only_recommended"] is True
    assert data["cheapest"] is not None
    assert data["cheapest"]["total_fare_inr"] == 0.0


def test_parse_query_fallback():
    resp = client.post("/parse-query", json={"query": "cheapest way from Hinjewadi to Swargate at 9 pm"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["from_text"] == "Hinjewadi"
    assert data["to_text"] == "Swargate"
    assert data["departure_time"] == "21:00"
    assert data["preference"] == "cheapest"

    resp2 = client.post("/parse-query", json={"query": "Vanaz to Ramwadi at 08:30"})
    assert resp2.status_code == 200
    d2 = resp2.json()
    assert d2["from_text"] == "Vanaz"
    assert d2["to_text"] == "Ramwadi"
    assert d2["departure_time"] == "08:30"
