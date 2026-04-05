/**
 * API client for the Urban Infrastructure Analyzer backend.
 *
 * All functions return parsed JSON (GeoJSON FeatureCollections or stats objects).
 * The base URL is configured via the REACT_APP_API_URL environment variable.
 */

const BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const url = `${BASE}${path}`;
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`API error ${response.status}: ${detail}`);
  }
  return response.json();
}

/** Fetch all infrastructure assets, optionally filtered by type. */
export function fetchInfrastructure(assetType = null, limit = 2000) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (assetType) params.set("asset_type", assetType);
  return request(`/api/v1/infrastructure?${params}`);
}

/** Query assets within a bounding box. */
export function queryWithinBounds(bounds, assetType = null) {
  return request("/api/v1/infrastructure/within-bounds", {
    method: "POST",
    body: JSON.stringify({
      min_lng: bounds.getWest(),
      min_lat: bounds.getSouth(),
      max_lng: bounds.getEast(),
      max_lat: bounds.getNorth(),
      asset_type: assetType || undefined,
    }),
  });
}

/** Query assets within a radius (meters) of a center point. */
export function queryWithinRadius(center, radiusM, assetType = null) {
  return request("/api/v1/infrastructure/within-radius", {
    method: "POST",
    body: JSON.stringify({
      lng: center.lng,
      lat: center.lat,
      radius_m: radiusM,
      asset_type: assetType || undefined,
    }),
  });
}

/** Query assets within a drawn polygon. */
export function queryWithinPolygon(latlngs, assetType = null) {
  const coordinates = latlngs.map((ll) => [ll.lng, ll.lat]);
  // Close the ring if not already closed
  if (
    coordinates.length > 0 &&
    (coordinates[0][0] !== coordinates[coordinates.length - 1][0] ||
      coordinates[0][1] !== coordinates[coordinates.length - 1][1])
  ) {
    coordinates.push([...coordinates[0]]);
  }
  return request("/api/v1/infrastructure/within-polygon", {
    method: "POST",
    body: JSON.stringify({
      coordinates,
      asset_type: assetType || undefined,
    }),
  });
}

/** Find assets near a specific asset by ID. */
export function queryNearby(assetId, radiusM = 500, assetType = null) {
  const params = new URLSearchParams({ radius_m: String(radiusM) });
  if (assetType) params.set("asset_type", assetType);
  return request(`/api/v1/infrastructure/${assetId}/nearby?${params}`);
}

/** Generate buffer zones around assets. */
export function fetchBufferAnalysis(radiusM = 100, assetType = null) {
  const params = new URLSearchParams({ radius_m: String(radiusM) });
  if (assetType) params.set("asset_type", assetType);
  return request(`/api/v1/infrastructure/buffer-analysis?${params}`);
}

/** Fetch aggregate spatial statistics. */
export function fetchStats() {
  return request("/api/v1/stats");
}

/** Build a download URL for GeoJSON export. */
export function exportGeoJSONUrl(assetType = null) {
  const params = new URLSearchParams();
  if (assetType) params.set("asset_type", assetType);
  return `${BASE}/api/v1/export/geojson?${params}`;
}

/** Build a download URL for CSV export. */
export function exportCSVUrl(assetType = null) {
  const params = new URLSearchParams();
  if (assetType) params.set("asset_type", assetType);
  return `${BASE}/api/v1/export/csv?${params}`;
}
