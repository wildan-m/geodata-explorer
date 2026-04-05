"""
Serialize SQLAlchemy model instances to GeoJSON-compliant dicts.

Handles the conversion from WKB (PostGIS binary) to GeoJSON geometry objects
and assembles Feature / FeatureCollection structures.
"""

import json
from typing import Any

from geoalchemy2.shape import to_shape

from app.models import Infrastructure


def infrastructure_to_feature(asset: Infrastructure) -> dict[str, Any]:
    """Convert a single Infrastructure row to a GeoJSON Feature dict."""
    shape = to_shape(asset.geometry)
    return {
        "type": "Feature",
        "geometry": json.loads(json.dumps(shape.__geo_interface__)),
        "properties": {
            "id": asset.id,
            "name": asset.name,
            "asset_type": asset.asset_type,
            "condition": asset.condition,
            "capacity": asset.capacity,
            "material": asset.material,
            "installed_year": asset.installed_year,
            "description": asset.description,
        },
    }


def to_feature_collection(assets: list[Infrastructure]) -> dict[str, Any]:
    """Wrap a list of Infrastructure rows in a GeoJSON FeatureCollection."""
    features = [infrastructure_to_feature(a) for a in assets]
    return {
        "type": "FeatureCollection",
        "features": features,
        "total_count": len(features),
    }


def assets_to_csv_rows(assets: list[Infrastructure]) -> list[dict[str, Any]]:
    """
    Flatten infrastructure assets into tabular rows suitable for CSV export.

    Geometry is represented as WKT for interoperability with desktop GIS tools.
    """
    rows = []
    for asset in assets:
        shape = to_shape(asset.geometry)
        rows.append(
            {
                "id": asset.id,
                "name": asset.name,
                "asset_type": asset.asset_type,
                "condition": asset.condition,
                "capacity": asset.capacity,
                "material": asset.material,
                "installed_year": asset.installed_year,
                "description": asset.description,
                "longitude": shape.centroid.x,
                "latitude": shape.centroid.y,
                "wkt": shape.wkt,
            }
        )
    return rows
