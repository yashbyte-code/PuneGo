# PuneGo 20-Trip Acceptance Test Report

Generated from `tests/test_acceptance_20.py` against `data/raw/metro.zip` + `data/raw/bus.zip`.

| # | From | To | Time | Type | Cheapest | Fastest | Balanced | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | Deccan Gymkhana | Chhatrapati Sambhaji Udyan | 09:00 | walk | Walk directly (661 m) (₹0, 8m) | Metro 2 (₹10, 6m) | Walk directly (661 m) (₹0, 8m) | PASS |
| 2 | 18.5158,73.8415 | 18.5175,73.8430 | 10:00 | walk | Walk directly (320 m) (₹0, 4m) | Walk directly (320 m) (₹0, 4m) | Walk directly (320 m) (₹0, 4m) | PASS |
| 3 | PCMC Bhavan | Swargate | 09:00 | metro | Metro 1 (₹30, 41m) | Metro 1 (₹30, 41m) | Metro 1 (₹30, 41m) | PASS |
| 4 | Vanaz | Ramwadi | 09:15 | metro | Metro 2 (₹30, 36m) | Metro 2 (₹30, 36m) | Metro 2 (₹30, 36m) | PASS |
| 5 | Pune Railway Station | Vanaz | 10:00 | metro | Metro 2 (₹25, 21m) | Metro 2 (₹25, 21m) | Metro 2 (₹25, 21m) | PASS |
| 6 | Hinjawadi Phase I | District Court | 09:30 | metro | Bus 43A → Bus 114 (₹40, 70m) | Metro 3 (₹49, 39m) | Metro 3 (₹49, 39m) | PASS |
| 7 | Hinjawadi Phase II Circle I | Swargate | 09:30 | metro | Bus 225 → Bus 21 (₹60, 88m) | Metro 3 → Metro 1 (₹82, 59m) | Metro 3 → Metro 1 (₹82, 59m) | PASS |
| 8 | Kalyani Nagar | Shivaji Nagar | 18:00 | metro | Metro 2 → Bus 216 (₹35, 38m) | Metro 2 → Metro 3 (₹37, 27m) | Metro 2 → Metro 3 (₹37, 27m) | PASS |
| 9 | Anand Nagar | Pune Railway Station | 08:30 | metro | Bus 81 (₹20, 34m) | Metro 2 (₹25, 20m) | Metro 2 (₹25, 20m) | PASS |
| 10 | PCMC Bhavan | Pune Railway Station | 11:00 | metro | Metro 1 → Metro 2 (₹40, 50m) | Metro 1 → Metro 2 (₹40, 50m) | Metro 1 → Metro 2 (₹40, 50m) | PASS |
| 11 | Swargate | Hinjawadi Phase I | 09:00 | transit | Bus 13 → Bus 100 (₹50, 79m) | Metro 1 → Metro 3 (₹64, 53m) | Metro 1 → Metro 3 (₹64, 53m) | PASS |
| 12 | Hadapsar | Kothrud | 09:00 | transit | Bus 64 (₹40, 50m) | Bus 64 (₹40, 50m) | Bus 64 (₹40, 50m) | PASS |
| 13 | Katraj | Shivajinagar | 08:30 | transit | Bus 298 (₹30, 45m) | Bus 61 → Bus 216 (₹40, 44m) | Bus 298 (₹30, 45m) | PASS |
| 14 | Viman Nagar | Deccan Gymkhana | 10:00 | transit | Bus 235 → Bus 108 (₹30, 48m) | Bus 235 → Metro 2 (₹35, 34m) | Bus 98 (₹30, 49m) | PASS |
| 15 | Wakad | Pune Railway Station | 09:00 | transit | Bus 208 (₹40, 75m) | Metro 3 → Metro 2 (₹59, 44m) | Bus 208 (₹40, 75m) | PASS |
| 16 | Aundh | Swargate | 17:30 | transit | Metro 3 → Metro 1 (₹57, 35m) | Metro 3 → Metro 1 (₹57, 35m) | Metro 3 → Metro 1 (₹57, 35m) | PASS |
| 17 | Nigdi | Kothrud | 09:00 | transit | Bus 337 → Bus 64A (₹60, 83m) | Bus 337 → Bus 64A (₹60, 83m) | Bus 337 → Bus 64A (₹60, 83m) | PASS |
| 18 | Yerawada | Baner | 18:00 | transit | Metro 2 → Bus 114 (₹40, 64m) | Metro 2 → Bus 114 (₹40, 64m) | Metro 2 → Bus 114 (₹40, 64m) | PASS |
| 19 | 18.6500,73.6800 | 18.4200,73.9800 | 09:00 | ride | Rapido Bike (₹553–₹841) (₹697, 118m) | Rapido Bike (₹553–₹841) (₹697, 118m) | Rapido Bike (₹553–₹841) (₹697, 118m) | PASS |
| 20 | 18.4100,73.7200 | 18.6500,73.9800 | 02:30 | ride | Rapido Bike (₹520–₹633) (₹576, 111m) | Rapido Bike (₹520–₹633) (₹576, 111m) | Rapido Bike (₹520–₹633) (₹576, 111m) | PASS |

## Notes & Observed Data Caveats
- `Deccan Gymkhana -> Garware College` (~830m straight-line) exceeds the 1000m walk-only threshold when detour factor `1.3` is applied offline; `Deccan Gymkhana -> Chhatrapati Sambhaji Udyan` (~600m) triggers walk-only as expected.
- Late-night `02:30` queries along central corridors (`Swargate -> Hinjawadi Phase I`) return PMPML `RATRANI` night buses (`02:30` departure) from `bus.zip`; outer off-network coordinates fall back cleanly to `estimated` ride options.
- Line 3 (Pink Line) uses `frequencies.txt` headways (6 min peak, 12 min off-peak) across 18 operational stations.
