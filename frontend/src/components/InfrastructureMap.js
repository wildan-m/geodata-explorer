import React, { useCallback, useEffect, useRef } from "react";
import {
  CircleMarker,
  GeoJSON,
  MapContainer,
  Polyline,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet";
import { colorForCondition, colorForType, labelForType } from "../utils/colors";

// Portland, OR — default center when no data is loaded
const DEFAULT_CENTER = [45.5152, -122.6784];
const DEFAULT_ZOOM = 13;

/**
 * Renders individual infrastructure features on the map.
 *
 * Points are drawn as colored circle markers sized by condition.
 * LineStrings are drawn as colored polylines.
 * Clicking any feature opens a popup with asset details.
 */
function FeatureLayer({ data, selectedFeature, onFeatureClick }) {
  if (!data || !data.features) return null;

  return data.features.map((feature) => {
    const { geometry, properties } = feature;
    const isSelected =
      selectedFeature && selectedFeature.properties.id === properties.id;

    if (geometry.type === "Point") {
      const [lng, lat] = geometry.coordinates;
      return (
        <CircleMarker
          key={`point-${properties.id}`}
          center={[lat, lng]}
          radius={isSelected ? 10 : 6}
          pathOptions={{
            color: isSelected ? "#000" : colorForType(properties.asset_type),
            fillColor: colorForType(properties.asset_type),
            fillOpacity: 0.85,
            weight: isSelected ? 3 : 1,
          }}
          eventHandlers={{
            click: () => onFeatureClick(feature),
          }}
        >
          <Popup>
            <FeaturePopup properties={properties} />
          </Popup>
        </CircleMarker>
      );
    }

    if (geometry.type === "LineString") {
      const positions = geometry.coordinates.map(([lng, lat]) => [lat, lng]);
      return (
        <Polyline
          key={`line-${properties.id}`}
          positions={positions}
          pathOptions={{
            color: colorForType(properties.asset_type),
            weight: isSelected ? 5 : 3,
            opacity: isSelected ? 1 : 0.75,
          }}
          eventHandlers={{
            click: () => onFeatureClick(feature),
          }}
        >
          <Popup>
            <FeaturePopup properties={properties} />
          </Popup>
        </Polyline>
      );
    }

    return null;
  });
}

/**
 * Popup content showing asset details when a feature is clicked.
 */
function FeaturePopup({ properties }) {
  return (
    <div style={{ minWidth: 180, fontSize: 13 }}>
      <strong>{properties.name}</strong>
      <div style={{ margin: "4px 0" }}>
        <span
          style={{
            display: "inline-block",
            width: 10,
            height: 10,
            borderRadius: "50%",
            backgroundColor: colorForType(properties.asset_type),
            marginRight: 6,
          }}
        />
        {labelForType(properties.asset_type)}
      </div>
      <div>
        Condition:{" "}
        <span style={{ color: colorForCondition(properties.condition), fontWeight: 600 }}>
          {properties.condition}
        </span>
      </div>
      {properties.material && <div>Material: {properties.material}</div>}
      {properties.installed_year && (
        <div>Installed: {properties.installed_year}</div>
      )}
      {properties.capacity && <div>Capacity: {properties.capacity}</div>}
      {properties.description && (
        <div style={{ marginTop: 4, fontStyle: "italic", color: "#555" }}>
          {properties.description}
        </div>
      )}
    </div>
  );
}

/**
 * Renders spatial query result overlays (polygons, buffers) on the map.
 */
function QueryResultLayer({ queryResult }) {
  const geoJsonRef = useRef();

  useEffect(() => {
    if (geoJsonRef.current) {
      geoJsonRef.current.clearLayers();
      if (queryResult) {
        geoJsonRef.current.addData(queryResult);
      }
    }
  }, [queryResult]);

  if (!queryResult) return null;

  return (
    <GeoJSON
      ref={geoJsonRef}
      key={JSON.stringify(queryResult).slice(0, 100)}
      data={queryResult}
      style={{
        color: "#1565C0",
        fillColor: "#42A5F5",
        fillOpacity: 0.15,
        weight: 2,
        dashArray: "5,5",
      }}
    />
  );
}

/**
 * Component that auto-fits the map view to the data extent.
 */
function FitBounds({ data }) {
  const map = useMap();

  useEffect(() => {
    if (!data || !data.features || data.features.length === 0) return;

    let minLat = 90, maxLat = -90, minLng = 180, maxLng = -180;

    for (const feature of data.features) {
      const coords =
        feature.geometry.type === "Point"
          ? [feature.geometry.coordinates]
          : feature.geometry.coordinates;

      for (const coord of coords) {
        const [lng, lat] = Array.isArray(coord[0]) ? coord : [coord[0], coord[1]];
        if (typeof lat === "number" && typeof lng === "number") {
          minLat = Math.min(minLat, lat);
          maxLat = Math.max(maxLat, lat);
          minLng = Math.min(minLng, lng);
          maxLng = Math.max(maxLng, lng);
        }
      }
    }

    if (minLat < maxLat && minLng < maxLng) {
      map.fitBounds(
        [
          [minLat, minLng],
          [maxLat, maxLng],
        ],
        { padding: [30, 30] }
      );
    }
  }, [data, map]);

  return null;
}

/**
 * Main map component.
 *
 * Displays infrastructure features and query result overlays on an interactive
 * Leaflet map. Supports draw interactions for spatial queries via the parent
 * component's draw handler.
 */
function InfrastructureMap({
  data,
  queryResult,
  selectedFeature,
  onFeatureClick,
  children,
}) {
  const handleFeatureClick = useCallback(
    (feature) => {
      if (onFeatureClick) onFeatureClick(feature);
    },
    [onFeatureClick]
  );

  return (
    <MapContainer
      center={DEFAULT_CENTER}
      zoom={DEFAULT_ZOOM}
      style={{ height: "100%", width: "100%" }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      <FitBounds data={data} />

      <FeatureLayer
        data={data}
        selectedFeature={selectedFeature}
        onFeatureClick={handleFeatureClick}
      />

      <QueryResultLayer queryResult={queryResult} />

      {children}
    </MapContainer>
  );
}

export default InfrastructureMap;
