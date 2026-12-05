# Graph Report - PuneGo  (2026-12-05)

## Corpus Check
- 29 files · ~10,971 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .zip 3, .example 1)

## Summary
- 344 nodes · 579 edges · 24 communities (19 shown, 5 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 20 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b01f48c8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- package.json
- gtfs_loader.py
- main.py
- maha_metro
- auto_rta
- test_ranking.py
- backend
- PuneGo Data Sources & Verification Log
- city
- rapido_bike
- PuneGo 20-Trip Acceptance Test Report
- punego.yaml
- external_apis
- ola_auto
- ola_mini
- uber_auto
- uber_go
- balanced_weights
- transit
- ride_estimates

## God Nodes (most connected - your core abstractions)
1. `load_config()` - 22 edges
2. `TransitNetwork` - 19 edges
3. `find_transit_journeys()` - 17 edges
4. `plan()` - 12 edges
5. `LatLng` - 12 edges
6. `parse_natural_query()` - 11 edges
7. `estimate_ride_options()` - 11 edges
8. `JourneyOption` - 10 edges
9. `geocode_pune()` - 9 edges
10. `rank_journeys()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `_make_journey()` --uses--> `JourneyOption`  [INFERRED]
  tests/test_ranking.py → backend/app/models.py
- `test_ride_estimates_are_labeled_estimated()` --uses--> `LatLng`  [INFERRED]
  tests/test_ranking.py → backend/app/models.py
- `_make_journey()` --uses--> `RouteLeg`  [INFERRED]
  tests/test_ranking.py → backend/app/models.py
- `test_pmpml_fare_slabs()` --calls--> `lookup_pmpml_fare()`  [EXTRACTED]
  tests/test_ranking.py → backend/app/fares.py
- `find_transit_journeys()` --uses--> `LatLng`  [INFERRED]
  backend/app/raptor.py → backend/app/models.py

## Import Cycles
- None detected.

## Communities (24 total, 5 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.12
Nodes (17): _build_deep_links(), estimate_ride_options(), _is_night_hour(), _is_peak_hour(), lookup_pmpml_fare(), JourneyOption, LatLng, RideOption (+9 more)

### Community 1 - "package.json"
Cohesion: 0.07
Nodes (37): dependencies, leaflet@^1.9.4, lucide-react@^0.460.0, react@^18.3.1, react-dom@^18.3.1, devDependencies, autoprefixer@^10.4.20, postcss@^8.4.49 (+29 more)

### Community 2 - "gtfs_loader.py"
Cohesion: 0.08
Nodes (16): lookup_metro_fare(), format_sec_to_hhmm(), get_transit_network(), parse_gtfs_time_sec(), RouteInfo, RoutePattern, Stop, TransitNetwork (+8 more)

### Community 3 - "main.py"
Cohesion: 0.06
Nodes (23): get_gemini_api_key(), get_otp_base_url(), get_router_backend(), load_config(), explain_journey(), _normalize_time_24h(), parse_natural_query(), _regex_parse_query() (+15 more)

### Community 4 - "maha_metro"
Cohesion: 0.24
Nodes (11): currency, slabs, smart_card_discount, metro_fares, maha_metro, puneri_metro_line3, slabs, currency (+3 more)

### Community 5 - "auto_rta"
Cohesion: 0.22
Nodes (9): base_fare, base_km, label, night_end_hour, night_multiplier, night_start_hour, per_km, surge_peak_multiplier (+1 more)

### Community 7 - "backend"
Cohesion: 0.10
Nodes (20): build, environment, ports, volumes, context, dockerfile, POSTGRES_DB, POSTGRES_PASSWORD (+12 more)

### Community 8 - "PuneGo Data Sources & Verification Log"
Cohesion: 0.15
Nodes (11): 1. Public Transit GTFS Feeds, 2. Geocoding, Routing & Map Tiles, 3. Official Fare Tables, PuneGo Data Sources & Verification Log, 1. Backend (FastAPI), 2. Frontend (React + Vite + Tailwind + Leaflet), 3. Docker (Optional), Architecture & Routing Note (+3 more)

### Community 9 - "city"
Cohesion: 0.22
Nodes (9): max_lat, max_lon, min_lat, min_lon, city, bbox, country, name (+1 more)

### Community 10 - "rapido_bike"
Cohesion: 0.25
Nodes (8): base_fare, base_km, label, min_fare, per_km, per_min, surge_peak_multiplier, rapido_bike

### Community 15 - "punego.yaml"
Cohesion: 0.22
Nodes (8): pmpml_fares, currency, daily_pass_pmc_pcmc, walking, fallback_detour_factor, fallback_speed_kmh, max_access_walk_meters, walk_only_max_meters

### Community 16 - "external_apis"
Cohesion: 0.25
Nodes (8): external_apis, gemini_model, nominatim_min_interval_sec, nominatim_url, nominatim_user_agent, osrm_base_url, overpass_url, photon_url

### Community 17 - "ola_auto"
Cohesion: 0.25
Nodes (8): base_fare, base_km, label, min_fare, per_km, per_min, surge_peak_multiplier, ola_auto

### Community 18 - "ola_mini"
Cohesion: 0.25
Nodes (8): base_fare, base_km, label, min_fare, per_km, per_min, surge_peak_multiplier, ola_mini

### Community 19 - "uber_auto"
Cohesion: 0.25
Nodes (8): uber_auto, base_fare, base_km, label, min_fare, per_km, per_min, surge_peak_multiplier

### Community 20 - "uber_go"
Cohesion: 0.25
Nodes (8): uber_go, base_fare, base_km, label, min_fare, per_km, per_min, surge_peak_multiplier

### Community 21 - "balanced_weights"
Cohesion: 0.33
Nodes (6): cost, time, transfers, walking_distance, ranking, balanced_weights

### Community 22 - "transit"
Cohesion: 0.40
Nodes (5): transit, default_bus_headway_minutes, departure_window_minutes, max_transfers, min_transfer_minutes

### Community 23 - "ride_estimates"
Cohesion: 0.50
Nodes (4): end, start, ride_estimates, peak_hours

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ride_estimates` connect `ride_estimates` to `auto_rta`, `rapido_bike`, `punego.yaml`, `ola_auto`, `ola_mini`, `uber_auto`, `uber_go`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `TransitNetwork` (e.g. with `lookup_metro_fare()` and `geocode_pune()`) actually correct?**
  _`TransitNetwork` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12096774193548387 - nodes in this community are weakly interconnected._
- **Why does `TransitNetwork` connect `gtfs_loader.py` to `main.py`, `main.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `find_transit_journeys()` (e.g. with `TransitNetwork` and `.find_nearby_stops()`) actually correct?**
  _`find_transit_journeys()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.0708245243128964 - nodes in this community are weakly interconnected._
- **Why does `load_config()` connect `main.py` to `main.py`, `gtfs_loader.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._