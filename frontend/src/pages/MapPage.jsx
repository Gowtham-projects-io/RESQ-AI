import React, { useEffect, useState } from "react";
import { GeoJSON, LayerGroup, MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import { Maximize2, Minimize2, Search } from "lucide-react";
import { resqApi } from "../services/api";

// Bundle Leaflet marker icons locally (avoids external CDN & works offline)
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

function MapFocusUpdater({ center, zoom }) {
  const map = useMap();
  useEffect(() => {
    if (center) map.setView(center, zoom || 10);
  }, [center, zoom, map]);
  return null;
}

export default function MapPage({ zones, selectedZone, onSelectZone, navicStatus }) {
  const [boundary, setBoundary] = useState(null);
  const [mapData, setMapData] = useState(null);
  const [layers, setLayers] = useState({
    boundary: true,
    zones: true,
    detections: true,
    hospitals: true,
    shelters: true,
    bridges: false,
  });
  const [searchQuery, setSearchQuery] = useState("");
  const [fullScreen, setFullScreen] = useState(false);

  useEffect(() => {
    resqApi.cmaBoundary().then(setBoundary).catch(() => {});
  }, []);

  useEffect(() => {
    resqApi.mapData(selectedZone).then(setMapData).catch(() => {});
  }, [selectedZone]);

  const activeZoneObj = zones.find((z) => z.zone_name === selectedZone);
  const mapCenter = activeZoneObj ? activeZoneObj.center : [13.06, 80.18];
  const mapZoom = activeZoneObj ? 11 : 9;

  const hospitals = (mapData?.osm_reference?.hospitals || []).filter((h) =>
    !searchQuery || h.name.toLowerCase().includes(searchQuery.toLowerCase())
  );
  const shelters = mapData?.osm_reference?.shelters || [];
  const bridges = mapData?.osm_reference?.bridges || [];
  const detections = mapData?.georeferenced_detections || [];

  return (
    <div className={fullScreen ? "fixed inset-0 z-50 bg-[#07111e] p-3 flex flex-col gap-3" : "space-y-4"}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-white">Chennai CMA Geospatial Intelligence Map</h1>
          <p className="text-xs text-slate-400">
            Expanded CMA (~5,904 km²) • Validated NavIC coordinates only •{" "}
            {navicStatus?.connected ? "NavIC Receiver Active" : "NavIC Disconnected (no live UAV pin)"}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setFullScreen((f) => !f)}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#0c1a2e] border border-slate-700 text-xs font-semibold text-cyan-300 min-h-[40px]"
        >
          {fullScreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          {fullScreen ? "Exit Fullscreen" : "Fullscreen Map"}
        </button>
      </div>

      {/* Controls */}
      <div className="bg-[#0c1a2e] border border-slate-800 rounded-xl p-3 flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2 text-xs">
          {[
            ["boundary", "CMA Boundary"],
            ["zones", "Zones"],
            ["detections", `Detections (${detections.length})`],
            ["hospitals", `Hospitals (${hospitals.length})`],
            ["shelters", `Shelters (${shelters.length})`],
            ["bridges", `Bridges (${bridges.length})`],
          ].map(([key, label]) => (
            <label
              key={key}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[#091526] border border-slate-700 cursor-pointer select-none min-h-[34px]"
            >
              <input
                type="checkbox"
                checked={layers[key]}
                onChange={(e) => setLayers((prev) => ({ ...prev, [key]: e.target.checked }))}
                className="accent-cyan-400"
              />
              <span>{label}</span>
            </label>
          ))}
        </div>

        <div className="relative w-full sm:w-56">
          <Search className="w-4 h-4 text-slate-400 absolute left-2.5 top-2.5" aria-hidden="true" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search hospitals..."
            aria-label="Search hospitals in selected Chennai CMA zone"
            className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-[#091526] border border-slate-700 text-xs text-white min-h-[36px]"
          />
        </div>
      </div>

      <div className={`${fullScreen ? "flex-1" : "h-[60vh] min-h-[360px]"} w-full rounded-xl overflow-hidden border border-slate-800`}>
        <MapContainer center={mapCenter} zoom={mapZoom} className="h-full w-full" scrollWheelZoom touchZoom>
          <MapFocusUpdater center={mapCenter} zoom={mapZoom} />
          <TileLayer
            attribution="&copy; OpenStreetMap contributors"
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {layers.boundary && boundary && (
            <GeoJSON
              data={boundary}
              style={(feat) => ({
                color: feat?.properties?.layer === "cma_legacy_boundary" ? "#f59e0b" : "#38bdf8",
                weight: feat?.properties?.layer === "cma_legacy_boundary" ? 2 : 2,
                fillOpacity: 0.06,
              })}
              onEachFeature={(feat, layer) => {
                layer.bindPopup(
                  `<strong>${feat.properties?.name || "CMA Boundary"}</strong><br/>Area: ${feat.properties?.area_km2 || "—"} km²<br/>${feat.properties?.source || ""}`
                );
              }}
            />
          )}

          {layers.zones &&
            zones
              .filter((z) => !selectedZone || z.zone_name === selectedZone)
              .map((z) => (
                <GeoJSON
                  key={z.zone_name}
                  data={z.geometry}
                  style={{ color: "#22d3ee", weight: 1.5, dashArray: "4 4", fillOpacity: 0.08 }}
                  eventHandlers={{ click: () => onSelectZone(z.zone_name) }}
                />
              ))}

          {layers.detections && (
            <LayerGroup>
              {detections.map((d) => (
                <Marker key={d.id} position={[d.latitude, d.longitude]}>
                  <Popup>
                    <div className="text-xs">
                      <strong>{d.class_name}</strong> ({Math.round(d.confidence * 100)}%)
                      <br />
                      Source: {d.positioning_source}
                      <br />
                      Quality: {d.coordinate_quality}
                      {d.uncertainty_m != null && (
                        <>
                          <br />
                          Uncertainty: ±{d.uncertainty_m} m
                        </>
                      )}
                    </div>
                  </Popup>
                </Marker>
              ))}
            </LayerGroup>
          )}

          {layers.hospitals &&
            hospitals.slice(0, 60).map((h) => (
              <Marker key={h.osm_id} position={[h.latitude, h.longitude]}>
                <Popup>
                  <div className="text-xs">
                    <strong>Hospital (OSM Reference)</strong>
                    <br />
                    {h.name}
                    <br />
                    Operational availability unverified
                  </div>
                </Popup>
              </Marker>
            ))}

          {layers.shelters &&
            shelters.map((s) => (
              <Marker key={s.osm_id} position={[s.latitude, s.longitude]}>
                <Popup>
                  <div className="text-xs">
                    <strong>Shelter (OSM Reference)</strong>
                    <br />
                    {s.name}
                  </div>
                </Popup>
              </Marker>
            ))}

          {layers.bridges &&
            bridges.slice(0, 60).map((b) => (
              <Marker key={b.osm_id} position={[b.latitude, b.longitude]}>
                <Popup>
                  <div className="text-xs">
                    <strong>Bridge ({b.highway || "road"})</strong>
                    <br />
                    {b.name}
                  </div>
                </Popup>
              </Marker>
            ))}
        </MapContainer>
      </div>

      {detections.length === 0 && (
        <p className="text-xs text-slate-400">
          No georeferenced detections on map yet. Coordinates are never fabricated; validate NavIC observations and run georeferencing to plot detections.
        </p>
      )}
    </div>
  );
}
