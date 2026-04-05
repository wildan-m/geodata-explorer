import React from "react";
import {
  ASSET_COLORS,
  colorForCondition,
  labelForType,
} from "../utils/colors";
import { exportCSVUrl, exportGeoJSONUrl } from "../utils/api";

/**
 * Sidebar panel containing filter controls, dataset statistics,
 * selected-feature details, and export buttons.
 */
function Sidebar({
  stats,
  assetTypeFilter,
  onAssetTypeChange,
  selectedFeature,
  queryResultCount,
  loading,
}) {
  return (
    <div style={styles.container}>
      <h2 style={styles.title}>Urban Infrastructure Analyzer</h2>

      {/* Asset type filter */}
      <Section title="Filter by Type">
        <select
          value={assetTypeFilter || ""}
          onChange={(e) => onAssetTypeChange(e.target.value || null)}
          style={styles.select}
        >
          <option value="">All types</option>
          {Object.keys(ASSET_COLORS).map((type) => (
            <option key={type} value={type}>
              {labelForType(type)}
            </option>
          ))}
        </select>
      </Section>

      {/* Drawing instructions */}
      <Section title="Spatial Query">
        <p style={styles.hint}>
          Use the draw tools on the map to select an area. Draw a rectangle for
          bounding-box queries or a polygon for containment queries. Draw a
          circle for radius queries.
        </p>
        {queryResultCount !== null && (
          <p style={styles.resultCount}>
            Query returned <strong>{queryResultCount}</strong> assets
          </p>
        )}
      </Section>

      {/* Statistics */}
      {stats && (
        <Section title="Dataset Overview">
          <div style={styles.statRow}>
            <span>Total assets</span>
            <strong>{stats.total_assets}</strong>
          </div>
          <div style={{ marginTop: 8 }}>
            <div style={styles.statLabel}>By type:</div>
            {Object.entries(stats.assets_by_type).map(([type, count]) => (
              <div key={type} style={styles.legendRow}>
                <span
                  style={{
                    ...styles.legendDot,
                    backgroundColor: ASSET_COLORS[type] || "#757575",
                  }}
                />
                <span style={styles.legendLabel}>{labelForType(type)}</span>
                <span style={styles.legendCount}>{count}</span>
              </div>
            ))}
          </div>
          <div style={{ marginTop: 8 }}>
            <div style={styles.statLabel}>By condition:</div>
            {Object.entries(stats.assets_by_condition).map(
              ([condition, count]) => (
                <div key={condition} style={styles.legendRow}>
                  <span
                    style={{
                      ...styles.legendDot,
                      backgroundColor: colorForCondition(condition),
                    }}
                  />
                  <span style={styles.legendLabel}>{condition}</span>
                  <span style={styles.legendCount}>{count}</span>
                </div>
              )
            )}
          </div>
        </Section>
      )}

      {/* Selected feature details */}
      {selectedFeature && (
        <Section title="Selected Asset">
          <div style={styles.detailRow}>
            <strong>{selectedFeature.properties.name}</strong>
          </div>
          <div style={styles.detailRow}>
            Type: {labelForType(selectedFeature.properties.asset_type)}
          </div>
          <div style={styles.detailRow}>
            Condition: {selectedFeature.properties.condition}
          </div>
          {selectedFeature.properties.material && (
            <div style={styles.detailRow}>
              Material: {selectedFeature.properties.material}
            </div>
          )}
          {selectedFeature.properties.installed_year && (
            <div style={styles.detailRow}>
              Installed: {selectedFeature.properties.installed_year}
            </div>
          )}
          {selectedFeature.properties.description && (
            <div style={{ ...styles.detailRow, fontStyle: "italic" }}>
              {selectedFeature.properties.description}
            </div>
          )}
        </Section>
      )}

      {/* Export */}
      <Section title="Export">
        <div style={styles.exportRow}>
          <a
            href={exportGeoJSONUrl(assetTypeFilter)}
            download
            style={styles.exportButton}
          >
            Download GeoJSON
          </a>
          <a
            href={exportCSVUrl(assetTypeFilter)}
            download
            style={styles.exportButton}
          >
            Download CSV
          </a>
        </div>
      </Section>

      {loading && <div style={styles.loading}>Loading...</div>}
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div style={styles.section}>
      <h3 style={styles.sectionTitle}>{title}</h3>
      {children}
    </div>
  );
}

const styles = {
  container: {
    width: 320,
    height: "100vh",
    overflowY: "auto",
    backgroundColor: "#1a1a2e",
    color: "#e0e0e0",
    padding: "16px 20px",
    fontFamily: "'Segoe UI', system-ui, sans-serif",
    fontSize: 13,
    boxSizing: "border-box",
  },
  title: {
    margin: "0 0 16px",
    fontSize: 18,
    fontWeight: 700,
    color: "#ffffff",
    borderBottom: "2px solid #3f51b5",
    paddingBottom: 8,
  },
  section: {
    marginBottom: 16,
  },
  sectionTitle: {
    margin: "0 0 8px",
    fontSize: 13,
    fontWeight: 600,
    color: "#90caf9",
    textTransform: "uppercase",
    letterSpacing: 0.5,
  },
  select: {
    width: "100%",
    padding: "6px 8px",
    borderRadius: 4,
    border: "1px solid #444",
    backgroundColor: "#16213e",
    color: "#e0e0e0",
    fontSize: 13,
  },
  hint: {
    margin: 0,
    lineHeight: 1.5,
    color: "#aaa",
  },
  resultCount: {
    marginTop: 6,
    color: "#66bb6a",
  },
  statRow: {
    display: "flex",
    justifyContent: "space-between",
    padding: "2px 0",
  },
  statLabel: {
    fontSize: 12,
    color: "#999",
    marginBottom: 4,
  },
  legendRow: {
    display: "flex",
    alignItems: "center",
    padding: "2px 0",
  },
  legendDot: {
    width: 10,
    height: 10,
    borderRadius: "50%",
    marginRight: 8,
    flexShrink: 0,
  },
  legendLabel: {
    flex: 1,
  },
  legendCount: {
    fontWeight: 600,
    color: "#fff",
    marginLeft: 8,
  },
  detailRow: {
    padding: "2px 0",
  },
  exportRow: {
    display: "flex",
    gap: 8,
  },
  exportButton: {
    flex: 1,
    display: "inline-block",
    padding: "8px 12px",
    borderRadius: 4,
    backgroundColor: "#3f51b5",
    color: "#fff",
    textAlign: "center",
    textDecoration: "none",
    fontSize: 12,
    fontWeight: 600,
  },
  loading: {
    textAlign: "center",
    padding: 12,
    color: "#90caf9",
  },
};

export default Sidebar;
