"""Chennai Metropolitan Area (CMA) GIS boundary, zones, and OpenStreetMap reference intelligence."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
from pyproj import Transformer
from shapely.geometry import Point, Polygon, box, shape
from shapely.ops import unary_union

from backend.config import get_settings


# Canonical UTM Zone 44N for metric distances/areas across Chennai & Tamil Nadu
WGS84 = "EPSG:4326"
UTM_CHENNAI = "EPSG:32644"
_TO_UTM = Transformer.from_crs(WGS84, UTM_CHENNAI, always_xy=True)


# Configurable CMA zones mapped over the expanded ~5,904 sq km region.
# Localities are example coverage areas; official boundary geometry determines extent.
CMA_ZONES: list[dict[str, Any]] = [
    {
        "zone_name": "North Chennai",
        "districts": ["Chennai", "Thiruvallur"],
        "sample_localities": ["Ennore", "Manali", "Madhavaram", "Tiruvottiyur", "Minjur", "Ponneri", "Gummidipoondi"],
        "bbox": [80.12, 13.10, 80.36, 13.45],
        "center": [13.21, 80.26],
    },
    {
        "zone_name": "Central Chennai",
        "districts": ["Chennai"],
        "sample_localities": ["Egmore", "T. Nagar", "Mylapore", "Perambur", "Anna Nagar", "Royapuram", "Guindy"],
        "bbox": [80.18, 12.99, 80.31, 13.12],
        "center": [13.06, 80.25],
    },
    {
        "zone_name": "West Chennai",
        "districts": ["Chennai", "Thiruvallur", "Kancheepuram"],
        "sample_localities": ["Ambattur", "Avadi", "Poonamallee", "Thiruninravur", "Tiruvallur", "Sriperumbudur"],
        "bbox": [79.82, 12.93, 80.19, 13.18],
        "center": [13.07, 80.02],
    },
    {
        "zone_name": "South Chennai",
        "districts": ["Chennai", "Chengalpattu"],
        "sample_localities": ["Adyar", "Velachery", "Perungudi", "Sholinganallur", "Pallavaram", "Tambaram"],
        "bbox": [80.10, 12.87, 80.28, 13.02],
        "center": [12.95, 80.20],
    },
    {
        "zone_name": "Outer North",
        "districts": ["Thiruvallur"],
        "sample_localities": ["Gummidipoondi", "Ponneri", "Pulicat Corridor", "Uthukottai"],
        "bbox": [79.85, 13.25, 80.35, 13.56],
        "center": [13.40, 80.12],
    },
    {
        "zone_name": "Outer South",
        "districts": ["Chengalpattu", "Kancheepuram"],
        "sample_localities": ["Vandalur", "Guduvancheri", "Maraimalai Nagar", "Chengalpattu", "Thiruporur"],
        "bbox": [79.92, 12.60, 80.26, 12.90],
        "center": [12.76, 80.09],
    },
    {
        "zone_name": "Outer West and North-West",
        "districts": ["Kancheepuram", "Thiruvallur", "Ranipet"],
        "sample_localities": ["Kundrathur", "Kancheepuram", "Tiruttani", "Arakkonam-side CMA fringe"],
        "bbox": [79.48, 12.75, 80.08, 13.28],
        "center": [13.00, 79.78],
    },
]


class CMAGeospatialService:
    """Loads official GIS boundaries, computes zone clipping, and serves OSM context."""

    def __init__(self) -> None:
        settings = get_settings()
        self.boundaries_dir = settings.data_dir / "boundaries"
        self.districts_path = self.boundaries_dir / "cma_districts_geoboundaries.geojson"
        self.legacy_path = self.boundaries_dir / "datameet_cma_legacy.geojson"
        self.osm_path = self.boundaries_dir / "osm_cma_infrastructure.json"
        self._districts_gdf: gpd.GeoDataFrame | None = None
        self._legacy_gdf: gpd.GeoDataFrame | None = None
        self._osm_cache: dict[str, Any] | None = None

    def is_boundary_loaded(self) -> bool:
        return self.districts_path.is_file() or self.legacy_path.is_file()

    def load_districts(self) -> gpd.GeoDataFrame:
        if self._districts_gdf is None:
            if not self.districts_path.is_file():
                raise FileNotFoundError(f"Official district GeoJSON missing at {self.districts_path}")
            gdf = gpd.read_file(str(self.districts_path))
            self._districts_gdf = gdf.to_crs(WGS84) if gdf.crs else gdf.set_crs(WGS84)
        return self._districts_gdf

    def load_legacy_cma(self) -> gpd.GeoDataFrame | None:
        if self._legacy_gdf is None and self.legacy_path.is_file():
            gdf = gpd.read_file(str(self.legacy_path))
            self._legacy_gdf = gdf.to_crs(WGS84) if gdf.crs else gdf.set_crs(WGS84)
        return self._legacy_gdf

    def get_boundary_geojson(self) -> dict[str, Any]:
        """Return combined official CMA district coverage + legacy CMDA outline + zone polygons."""
        features: list[dict[str, Any]] = []
        total_area_km2 = 0.0

        if self.districts_path.is_file():
            gdf = self.load_districts()
            gdf_utm = gdf.to_crs(UTM_CHENNAI)
            for idx, row in gdf.iterrows():
                area_km2 = round(float(gdf_utm.loc[idx, "geometry"].area / 1e6), 2)
                total_area_km2 += area_km2
                features.append({
                    "type": "Feature",
                    "properties": {
                        "layer": "cma_district",
                        "name": row.get("shapeName", "District"),
                        "shapeID": row.get("shapeID", ""),
                        "area_km2": area_km2,
                        "source": "geoBoundaries IND ADM2 (Expanded CMA Districts: Chennai, Thiruvallur, Kancheepuram/Chengalpattu, Ranipet)",
                    },
                    "geometry": json.loads(gpd.GeoSeries([row.geometry]).to_json())["features"][0]["geometry"],
                })

        legacy = self.load_legacy_cma()
        if legacy is not None:
            leg_utm = legacy.to_crs(UTM_CHENNAI)
            for idx, row in legacy.iterrows():
                features.append({
                    "type": "Feature",
                    "properties": {
                        "layer": "cma_legacy_boundary",
                        "name": row.get("Name", "Legacy CMDA Boundary (1,189 km2)"),
                        "area_km2": round(float(leg_utm.loc[idx, "geometry"].area / 1e6), 2),
                        "source": "DataMeet Municipal_Spatial_Data/Chennai/CMA.kml",
                    },
                    "geometry": json.loads(gpd.GeoSeries([row.geometry]).to_json())["features"][0]["geometry"],
                })

        return {
            "type": "FeatureCollection",
            "metadata": {
                "target_cma_area_km2": 5904,
                "loaded_district_union_area_km2": round(total_area_km2, 2),
                "crs": WGS84,
                "metric_crs": UTM_CHENNAI,
                "note": (
                    "Expanded CMA (~5,904 sq km under G.O.(Ms.) No. 184) spans Chennai, Tiruvallur, "
                    "Kancheepuram, Chengalpattu, and eastern Ranipet taluks. District polygons from "
                    "geoBoundaries ADM2 and legacy CMDA KML from DataMeet provide verified open GIS context."
                ),
            },
            "features": features,
        }

    def get_zones(self) -> list[dict[str, Any]]:
        """Return configurable CMA zones clipped against loaded district union where available."""
        union_geom = None
        if self.districts_path.is_file():
            union_geom = unary_union(self.load_districts().geometry)

        zones_out: list[dict[str, Any]] = []
        for z in CMA_ZONES:
            minx, miny, maxx, maxy = z["bbox"]
            zone_poly = box(minx, miny, maxx, maxy)
            if union_geom is not None:
                clipped = zone_poly.intersection(union_geom)
                if not clipped.is_empty:
                    zone_poly = clipped
            area_km2 = round(self._geom_area_km2(zone_poly), 2)
            zones_out.append({
                "zone_name": z["zone_name"],
                "districts": z["districts"],
                "sample_localities": z["sample_localities"],
                "center": z["center"],
                "bbox": z["bbox"],
                "clipped_area_km2": area_km2,
                "geometry": json.loads(gpd.GeoSeries([zone_poly]).to_json())["features"][0]["geometry"],
            })
        return zones_out

    def _geom_area_km2(self, geom: Any) -> float:
        gs = gpd.GeoSeries([geom], crs=WGS84).to_crs(UTM_CHENNAI)
        return float(gs.geometry.area.iloc[0] / 1e6)

    def point_in_cma(self, lat: float, lon: float) -> bool:
        """Check whether a coordinate lies within the loaded CMA district envelope."""
        if not self.districts_path.is_file():
            return 12.2 <= lat <= 13.6 and 79.1 <= lon <= 80.4
        pt = Point(lon, lat)
        return bool(self.load_districts().geometry.contains(pt).any())

    def find_zone_for_point(self, lat: float, lon: float) -> str | None:
        """Determine which CMA zone bbox/polygon contains a coordinate."""
        for z in CMA_ZONES:
            minx, miny, maxx, maxy = z["bbox"]
            if minx <= lon <= maxx and miny <= lat <= maxy:
                return z["zone_name"]
        return None

    def load_osm_infrastructure(self) -> dict[str, Any]:
        """Load cached OpenStreetMap reference data (hospitals, shelters, bridges)."""
        if self._osm_cache is None:
            if self.osm_path.is_file():
                self._osm_cache = json.loads(self.osm_path.read_text(encoding="utf-8"))
            else:
                self._osm_cache = {
                    "source": "OpenStreetMap reference dataset not downloaded",
                    "disclaimer": "No cached OSM infrastructure file found.",
                    "hospitals": [],
                    "shelters": [],
                    "bridges": [],
                }
        return self._osm_cache

    @staticmethod
    def distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Compute accurate planar distance in meters using EPSG:32644."""
        x1, y1 = _TO_UTM.transform(lon1, lat1)
        x2, y2 = _TO_UTM.transform(lon2, lat2)
        return round(math.hypot(x2 - x1, y2 - y1), 2)

    def analyze_proximity(
        self,
        lat: float,
        lon: float,
        zone_name: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        """Find nearest OSM hospitals, shelters, and bridges for a validated NavIC location."""
        osm = self.load_osm_infrastructure()
        in_cma = self.point_in_cma(lat, lon)
        detected_zone = zone_name or self.find_zone_for_point(lat, lon)

        def _nearest(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
            enriched = []
            for item in items:
                d_m = self.distance_meters(lat, lon, item["latitude"], item["longitude"])
                enriched.append({**item, "distance_m": d_m, "distance_km": round(d_m / 1000.0, 3)})
            enriched.sort(key=lambda x: x["distance_m"])
            return enriched[:limit]

        hospitals = _nearest(osm.get("hospitals", []))
        shelters = _nearest(osm.get("shelters", []))
        bridges = _nearest(osm.get("bridges", []))

        return {
            "in_cma_boundary": in_cma,
            "zone_name": detected_zone,
            "nearest_hospitals": hospitals,
            "nearest_shelters": shelters,
            "nearby_bridges": bridges,
            "osm_disclaimer": (
                "OpenStreetMap features provide geographic reference only. "
                "Hospital capacity, shelter readiness, and road passability are NOT verified by OSM alone."
            ),
        }


_CMA_SERVICE: CMAGeospatialService | None = None


def get_cma_service() -> CMAGeospatialService:
    """Return singleton CMAGeospatialService."""
    global _CMA_SERVICE
    if _CMA_SERVICE is None:
        _CMA_SERVICE = CMAGeospatialService()
    return _CMA_SERVICE
