import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet-draw";

/**
 * Leaflet Draw integration for spatial query interactions.
 *
 * Adds rectangle, polygon, and circle drawing tools to the map.
 * When the user completes a drawing, onDrawCreated is called with
 * the shape type and relevant geometry parameters (bounds, latlngs,
 * center + radius) that the parent can forward to the spatial query API.
 */
function DrawControl({ onDrawCreated }) {
  const map = useMap();
  const drawControlRef = useRef(null);

  useEffect(() => {
    if (!map || drawControlRef.current) return;

    // Configure which drawing tools are available
    const drawControl = new L.Control.Draw({
      position: "topright",
      draw: {
        polyline: false,
        marker: false,
        circlemarker: false,
        // Rectangle for bounding-box queries
        rectangle: {
          shapeOptions: {
            color: "#1565C0",
            weight: 2,
            fillOpacity: 0.1,
          },
        },
        // Polygon for arbitrary containment queries
        polygon: {
          allowIntersection: false,
          shapeOptions: {
            color: "#1565C0",
            weight: 2,
            fillOpacity: 0.1,
          },
        },
        // Circle for radius queries
        circle: {
          shapeOptions: {
            color: "#1565C0",
            weight: 2,
            fillOpacity: 0.1,
          },
        },
      },
      edit: false,
    });

    map.addControl(drawControl);
    drawControlRef.current = drawControl;

    // Handle draw completion events
    const handleCreated = (event) => {
      const { layer, layerType } = event;

      if (layerType === "rectangle") {
        onDrawCreated({
          type: "bounds",
          bounds: layer.getBounds(),
          layer,
        });
      } else if (layerType === "polygon") {
        onDrawCreated({
          type: "polygon",
          latlngs: layer.getLatLngs()[0], // outer ring
          layer,
        });
      } else if (layerType === "circle") {
        onDrawCreated({
          type: "circle",
          center: layer.getLatLng(),
          radius: layer.getRadius(), // meters
          layer,
        });
      }
    };

    map.on(L.Draw.Event.CREATED, handleCreated);

    return () => {
      map.off(L.Draw.Event.CREATED, handleCreated);
      if (drawControlRef.current) {
        map.removeControl(drawControlRef.current);
        drawControlRef.current = null;
      }
    };
  }, [map, onDrawCreated]);

  return null;
}

export default DrawControl;
