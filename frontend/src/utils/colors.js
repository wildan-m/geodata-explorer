/**
 * Color palette for infrastructure asset types.
 *
 * Each asset type has a distinct color for map markers and legend entries.
 * Colors are chosen for high contrast against both light and dark map tiles.
 */

const ASSET_COLORS = {
  water_main: "#2196F3",       // blue
  power_line: "#FF9800",       // amber
  transit_stop: "#4CAF50",     // green
  fire_hydrant: "#F44336",     // red
  stormwater_drain: "#00BCD4", // cyan
  telecom_node: "#9C27B0",     // purple
};

const CONDITION_COLORS = {
  excellent: "#2E7D32",
  good: "#66BB6A",
  fair: "#FFC107",
  poor: "#FF9800",
  critical: "#D32F2F",
};

/**
 * Return the display color for a given asset type.
 * Falls back to gray for unknown types.
 */
export function colorForType(assetType) {
  return ASSET_COLORS[assetType] || "#757575";
}

/**
 * Return the display color for a given condition rating.
 */
export function colorForCondition(condition) {
  return CONDITION_COLORS[condition] || "#757575";
}

/**
 * Human-readable label for an asset type slug.
 */
export function labelForType(assetType) {
  return assetType
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export { ASSET_COLORS, CONDITION_COLORS };
