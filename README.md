# Project Hometowns

**A Belonging & Accessibility Index for Edmonton neighbourhoods.**

I arrived in Edmonton as an international student and found it hard to reach the places where
community actually happens: parks, schools, transit, groceries. Cities measure roads and pipes
in detail, but rarely measure whether a neighbourhood makes it easy to belong. Project Hometowns
is a civic-tech prototype that scores every Edmonton neighbourhood on that access, using only
open city data.

## How the index works

`projecthometowns.py` projects every dataset to UTM 12N (EPSG:32612) so distances are in metres,
then scores each neighbourhood centroid:

| Component | Measure | Weight |
|---|---|---|
| Transit (T) | distance to the nearest LRT station, scaled 0–1 over 1.5 km | 0.2 |
| Active mobility (P) | 1 if a bike route is within 500 m | 0.2 |
| Green space (I) | distance to the nearest park, scaled 0–1 over 1.5 km | 0.2 |
| Schools | count within a 1.5 km buffer | 0.3 each |
| Groceries | grocery businesses (from business licences) within 1.5 km | 0.1 each |

Neighbourhoods with more than 500 residents aged 0–19 (2019 municipal census) get a 1.2× boost on
the destination part of the score, since access to schools and food matters most where kids live.

## Outputs

- `output/PROJECT_HOMETOWNS_FULL.geojson`: every neighbourhood with its score and amenity counts
- `output/PROJECT_HOMETOWNS_SUBSET.geojson`: the urban core (University, Strathcona, Oliver,
  Downtown), with high scorers (> 0.8) marked for the map prototype
- `output/PROJECT_HOMETOWNS_FINAL.geojson`: the earlier full-city run used in the pitch, which also
  counted recreation facilities

Drop any of them into [geojson.io](https://geojson.io) or QGIS to see the map.

## Run it

```bash
pip install -r requirements.txt
cd data && python ../projecthometowns.py
```

## Pitch and prototype

`artifact/` has the pitch deck, the MVP prototype (scored nodes across Edmonton, with Boyle Street
as a worked example) and the website mockups.

## Data

All inputs are City of Edmonton open data, downloaded in February 2026 from
[data.edmonton.ca](https://data.edmonton.ca): neighbourhood centroids, LRT stations and stops,
bike routes, parks, Edmonton Public Schools (2019), attractions, business licences, and the 2019
municipal census population by age.

Contains information licensed under the Open Government Licence – City of Edmonton.
