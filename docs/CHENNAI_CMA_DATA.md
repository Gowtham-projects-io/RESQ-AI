# Chennai Metropolitan Area (CMA) GIS Data Documentation

## Official Jurisdiction Context
- **Authority:** Chennai Metropolitan Development Authority (CMDA)
- **Expanded CMA Coverage:** ~5,904 sq km (expanded under Tamil Nadu G.O.(Ms.) No. 184 from the legacy 1,189 sq km boundary)
- **Administrative Districts Spanned:** Chennai, Tiruvallur, Kancheepuram, Chengalpattu, and parts of Ranipet.

## Datasets Included in `data/boundaries/`
1. **`cma_districts_geoboundaries.geojson`**
   - **Source:** geoBoundaries Open ADM2 Snapshot (`https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/`)
   - **Coverage:** Chennai (`175.52 km²`), Thiruvallur (`3,377.80 km²`), Kancheepuram (`2,719.96 km²`, pre-Chengalpattu split in this ADM2 snapshot), and Ranipet (`1,979.17 km²`).
   - **License:** CC BY 4.0 (geoBoundaries).
2. **`datameet_cma_legacy.kml` / `datameet_cma_legacy.geojson`**
   - **Source:** DataMeet `Municipal_Spatial_Data/Chennai/CMA.kml`
   - **Coverage:** Legacy 1,187.46 km² CMDA outline for inner-core reference comparison.
3. **`osm_cma_infrastructure.json`**
   - **Source:** OpenStreetMap contributors via Overpass API (`bbox: 12.45,79.55,13.55,80.35`)
   - **Contents:** 250 reference hospitals, 5 tagged emergency shelters, 200 major arterial road bridges.
   - **License:** Open Database License (ODbL).

## Coordinate Reference Systems
- **Storage & Web Map (Leaflet / GeoJSON):** `EPSG:4326` (WGS 84)
- **Metric Distance & Area Calculations:** `EPSG:32644` (WGS 84 / UTM Zone 44N)

## Configurable Zones
Seven zones (`North Chennai`, `Central Chennai`, `West Chennai`, `South Chennai`, `Outer North`, `Outer South`, `Outer West and North-West`) are dynamically clipped against the loaded district polygons.

## Geographic Limitations
- Official CMDA Third Master Plan taluk-level boundary shapefiles are not redistributed bulk-open by CMDA in a single vector download; therefore `cma_districts_geoboundaries.geojson` supplies the district-level envelope while `datameet_cma_legacy.geojson` preserves the legacy 1,189 km² core. Drop an official CMDA expanded vector boundary directly into `data/boundaries/` if provided by CMDA.
- OpenStreetMap infrastructure is geographic context only—it does NOT verify hospital bed availability, shelter readiness, or flood-time bridge passability.
