# PuneGo — Unified Commute Planner for Pune

PuneGo compares **Walking**, **PMPML Buses**, **Pune Metro** (Purple, Aqua, and operational Pink Line 3 stations), and **Private Rides** (Auto-rickshaw meter, Rapido Bike, Uber, Ola) in one mobile-friendly view and recommends:
- **Cheapest** route
- **Fastest** route
- **Balanced** route (`w1*cost + w2*time + w3*transfers + w4*walking_distance`)

Every number is tagged by data quality: `official fare`, `scheduled time`, or `estimated`.

---

## Architecture & Routing Note
- **Transit Routing:** Uses a built-in **RAPTOR** router (`backend/app/raptor.py`) over verified Pune GTFS archives (`data/raw/metro.zip` and `data/raw/bus.zip`) paired with **OSRM** for walking and road distances. OpenTripPlanner (OTP) was skipped as the default local runner because Java is not installed on the host and OTP requires a large JVM + OSM `.pbf` graph build; `PUNEGO_ROUTER_BACKEND` in `.env` allows swapping in an OTP adapter later.
- **Configuration:** All walk limits, fare slabs, ride rate cards, and ranking weights live in [config/punego.yaml](config/punego.yaml).
- **Data Sources:** Logged with URLs and retrieval dates in [data/sources.md](data/sources.md).
- **Optional AI:** Set `GEMINI_API_KEY` in `.env` to enable Gemini natural-language query parsing and plain-English route explanations. Without a key, PuneGo works normally.

---

## Local Setup

### 1. Backend (FastAPI)
```powershell
pip install -r backend/requirements.txt
$env:PYTHONPATH = "backend"
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite + Tailwind + Leaflet)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Docker (Optional)
```powershell
docker compose up --build
```

---

## Running Tests
```powershell
pytest -v
```
