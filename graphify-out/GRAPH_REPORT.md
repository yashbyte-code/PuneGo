# Graph Report - PuneGo  (2026-12-05)

## Corpus Check
- 29 files · ~10,618 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: .zip 3, .example 1, (none) 1)

## Summary
- 339 nodes · 569 edges · 15 communities (10 shown, 5 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 27 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- main.py
- package.json
- gtfs_loader.py
- load_config
- punego.yaml
- auto_rta
- test_ranking.py
- backend
- PuneGo Data Sources & Verification Log
- city
- ola_auto
- PuneGo 20-Trip Acceptance Test Report

## God Nodes (most connected - your core abstractions)
1. `load_config()` - 22 edges
2. `TransitNetwork` - 19 edges
3. `find_transit_journeys()` - 17 edges
4. `LatLng` - 12 edges
5. `plan()` - 12 edges
6. `estimate_ride_options()` - 11 edges
7. `JourneyOption` - 10 edges
8. `parse_natural_query()` - 10 edges
9. `get_osrm_route()` - 9 edges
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
- `rank_journeys()` --uses--> `JourneyOption`  [INFERRED]
  backend/app/ranking.py → backend/app/models.py

## Import Cycles
- None detected.

## Communities (15 total, 5 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.08
Nodes (27): get_gemini_api_key(), get_router_backend(), explain_journey(), parse_natural_query(), geocode_pune(), explain(), geocode(), _get_network() (+19 more)

### Community 1 - "package.json"
Cohesion: 0.07
Nodes (37): dependencies, leaflet@^1.9.4, lucide-react@^0.460.0, react@^18.3.1, react-dom@^18.3.1, devDependencies, autoprefixer@^10.4.20, postcss@^8.4.49 (+29 more)

### Community 2 - "gtfs_loader.py"
Cohesion: 0.07
Nodes (13): get_otp_base_url(), format_sec_to_hhmm(), get_transit_network(), parse_gtfs_time_sec(), RouteInfo, RoutePattern, Stop, TransitNetwork (+5 more)

### Community 3 - "load_config"
Cohesion: 0.11
Nodes (14): load_config(), _build_deep_links(), estimate_ride_options(), _is_night_hour(), _is_peak_hour(), lookup_metro_fare(), lookup_pmpml_fare(), _normalize() (+6 more)

### Community 4 - "punego.yaml"
Cohesion: 0.06
Nodes (38): cost, time, transfers, walking_distance, external_apis, gemini_model, nominatim_min_interval_sec, nominatim_url (+30 more)

### Community 5 - "auto_rta"
Cohesion: 0.04
Nodes (45): base_fare, base_km, label, night_end_hour, night_multiplier, night_start_hour, per_km, surge_peak_multiplier (+37 more)

### Community 7 - "backend"
Cohesion: 0.10
Nodes (20): build, environment, ports, volumes, context, dockerfile, POSTGRES_DB, POSTGRES_PASSWORD (+12 more)

### Community 8 - "PuneGo Data Sources & Verification Log"
Cohesion: 0.15
Nodes (11): 1. Public Transit GTFS Feeds, 2. Geocoding, Routing & Map Tiles, 3. Official Fare Tables, PuneGo Data Sources & Verification Log, 1. Backend (FastAPI), 2. Frontend (React + Vite + Tailwind + Leaflet), 3. Docker (Optional), Architecture & Routing Note (+3 more)

### Community 9 - "city"
Cohesion: 0.22
Nodes (9): max_lat, max_lon, min_lat, min_lon, city, bbox, country, name (+1 more)

### Community 10 - "ola_auto"
Cohesion: 0.25
Nodes (8): base_fare, base_km, label, min_fare, per_km, per_min, surge_peak_multiplier, ola_auto

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ride_estimates` connect `auto_rta` to `ola_auto`, `punego.yaml`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `TransitNetwork` (e.g. with `lookup_metro_fare()` and `geocode_pune()`) actually correct?**
  _`TransitNetwork` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08082706766917293 - nodes in this community are weakly interconnected._
- **Why does `TransitNetwork` connect `gtfs_loader.py` to `main.py`, `load_config`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `find_transit_journeys()` (e.g. with `TransitNetwork` and `.find_nearby_stops()`) actually correct?**
  _`find_transit_journeys()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.0708245243128964 - nodes in this community are weakly interconnected._
- **Why does `load_config()` connect `load_config` to `main.py`, `gtfs_loader.py`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._