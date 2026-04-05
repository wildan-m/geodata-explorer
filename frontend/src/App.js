import React, { useCallback, useState } from "react";
import DrawControl from "./components/DrawControl";
import InfrastructureMap from "./components/InfrastructureMap";
import Sidebar from "./components/Sidebar";
import { useInfrastructure } from "./hooks/useInfrastructure";
import {
  queryWithinBounds,
  queryWithinPolygon,
  queryWithinRadius,
} from "./utils/api";

/**
 * Root application component.
 *
 * Orchestrates the map, sidebar, and draw interactions. When the user draws
 * a shape on the map, the corresponding spatial query is sent to the backend
 * and results are displayed as an overlay.
 */
function App() {
  const [assetTypeFilter, setAssetTypeFilter] = useState(null);
  const [selectedFeature, setSelectedFeature] = useState(null);
  const [queryResult, setQueryResult] = useState(null);
  const [queryResultCount, setQueryResultCount] = useState(null);

  const { data, stats, loading, error } = useInfrastructure(assetTypeFilter);

  /**
   * Handle completed draw events by dispatching the appropriate spatial query.
   */
  const handleDrawCreated = useCallback(
    async (drawEvent) => {
      try {
        let result;

        switch (drawEvent.type) {
          case "bounds":
            result = await queryWithinBounds(
              drawEvent.bounds,
              assetTypeFilter
            );
            break;
          case "polygon":
            result = await queryWithinPolygon(
              drawEvent.latlngs,
              assetTypeFilter
            );
            break;
          case "circle":
            result = await queryWithinRadius(
              drawEvent.center,
              drawEvent.radius,
              assetTypeFilter
            );
            break;
          default:
            return;
        }

        setQueryResult(result);
        setQueryResultCount(result.total_count);
      } catch (err) {
        console.error("Spatial query failed:", err);
      }
    },
    [assetTypeFilter]
  );

  return (
    <div style={styles.root}>
      <Sidebar
        stats={stats}
        assetTypeFilter={assetTypeFilter}
        onAssetTypeChange={setAssetTypeFilter}
        selectedFeature={selectedFeature}
        queryResultCount={queryResultCount}
        loading={loading}
      />
      <div style={styles.mapContainer}>
        {error && <div style={styles.error}>{error}</div>}
        <InfrastructureMap
          data={data}
          queryResult={queryResult}
          selectedFeature={selectedFeature}
          onFeatureClick={setSelectedFeature}
        >
          <DrawControl onDrawCreated={handleDrawCreated} />
        </InfrastructureMap>
      </div>
    </div>
  );
}

const styles = {
  root: {
    display: "flex",
    height: "100vh",
    width: "100vw",
    overflow: "hidden",
  },
  mapContainer: {
    flex: 1,
    position: "relative",
  },
  error: {
    position: "absolute",
    top: 10,
    left: "50%",
    transform: "translateX(-50%)",
    zIndex: 1000,
    backgroundColor: "#d32f2f",
    color: "#fff",
    padding: "8px 16px",
    borderRadius: 4,
    fontSize: 13,
  },
};

export default App;
