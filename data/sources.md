# PuneGo Data Sources & Verification Log

Every dataset, API, and fare table used by PuneGo is logged here with its source URL, retrieval date, and verification notes.

---

## 1. Public Transit GTFS Feeds

| Dataset | Source URL | Retrieved | Status | Notes |
|---|---|---|---|---|
| **Pune PMPML Bus GTFS** (`bus.zip`) | https://github.com/reclaimchennai/India_GTFS/tree/main/maharashtra/pune | 2026-12-05 | Verified | 689 routes, 7,011 stops, 9,738 trips, 403,618 stop_times |
| **Pune PMPML Compat GTFS** (`pmpml_gtfs_compat.zip`) | https://github.com/croyla/pmpml-gtfs | 2026-12-05 | Verified (backup) | 346 routes, 7,011 stops, 9,738 trips, 403,618 stop_times |
| **Pune Metro GTFS** (`metro.zip`) | https://github.com/reclaimchennai/India_GTFS/tree/main/maharashtra/pune | 2026-12-05 | Verified (feed 2026-12-04) | 3 lines (Purple, Aqua, Pink/Line 3 with 18 operational stops), 44 stops, 1,600 trips, 23,298 stop_times, official `fare_attributes.txt` & `fare_rules.txt` |

## 2. Geocoding, Routing & Map Tiles

| Need | Source | URL | Rate Limit / Policy |
|---|---|---|---|
| Place search / geocoding | Nominatim (OSM) + Photon fallback | https://nominatim.openstreetmap.org / https://photon.komoot.io | Max 1 req/sec on Nominatim with explicit `User-Agent` |
| Map tiles | OpenStreetMap | https://tile.openstreetmap.org/{z}/{x}/{y}.png | Attribution `© OpenStreetMap contributors` required in UI |
| Walking & road distance/time | OSRM Public Demo / Self-hosted | https://router.project-osrm.org | Used for walking legs and road distance/ETA for ride estimates |
| Nearby stops / auto stands | Overpass API (OSM) | https://overpass-api.de/api/interpreter | Partial coverage for `amenity=taxi` |

## 3. Official Fare Tables

| Mode | Source | Retrieved | Data Quality Label |
|---|---|---|---|
| **Pune Metro (Purple & Aqua)** | Maha Metro official distance-slab tariff (₹10–₹50 Token/QR, 10% Smart Card discount) | 2026-12-05 | `official fare` |
| **Puneri Metro (Line 3 / Pink)** | PMRDA / Puneri Metro PPP distance-slab tariff (₹12–₹62) | 2026-12-05 | `official fare` (pending official Line 3 table verification) |
| **PMPML Bus** | PMPML stage/distance-based ordinary fare chart (₹10 per 5 km band) | 2026-12-05 | `official fare` |
| **Auto-Rickshaw (Meter)** | Pune RTA regulated meter rate (₹30 first 1.5 km, ₹20/km, +25% 12 AM–5 AM) | 2026-12-05 | `estimated` |
| **Uber / Ola / Rapido** | No public APIs; road distance × per-km rate + time + peak multiplier | 2026-12-05 | `estimated` (with deep links) |
