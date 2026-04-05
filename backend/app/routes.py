"""
API route definitions for infrastructure spatial queries and export.

All spatial endpoints return GeoJSON FeatureCollections. Export endpoints
provide the same data in alternative formats (raw GeoJSON file, CSV).
"""

import csv
import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Infrastructure
from app.schemas import (
    BoundingBoxQuery,
    BufferResult,
    GeoJSONFeatureCollection,
    PolygonQuery,
    RadiusQuery,
    SpatialStats,
)
from app.serializers import assets_to_csv_rows, to_feature_collection
from app.spatial import (
    generate_buffers,
    get_spatial_stats,
    query_nearby,
    query_within_bounds,
    query_within_polygon,
    query_within_radius,
)

router = APIRouter(prefix="/api/v1")


# ---------------------------------------------------------------------------
# Infrastructure CRUD & spatial query endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/infrastructure",
    response_model=GeoJSONFeatureCollection,
    summary="List infrastructure assets",
    description="Retrieve infrastructure assets with optional filtering by type. "
    "Returns a GeoJSON FeatureCollection.",
)
async def list_infrastructure(
    asset_type: Optional[str] = Query(None, description="Filter by asset type"),
    limit: int = Query(500, ge=1, le=5000, description="Max results to return"),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Infrastructure)
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await db.execute(stmt)
    assets = list(result.scalars().all())
    return to_feature_collection(assets)


@router.post(
    "/infrastructure/within-bounds",
    response_model=GeoJSONFeatureCollection,
    summary="Query within bounding box",
    description="Return all infrastructure assets whose geometry falls within "
    "the specified axis-aligned bounding box.",
)
async def within_bounds(query: BoundingBoxQuery, db: AsyncSession = Depends(get_db)):
    assets = await query_within_bounds(
        db,
        min_lng=query.min_lng,
        min_lat=query.min_lat,
        max_lng=query.max_lng,
        max_lat=query.max_lat,
        asset_type=query.asset_type,
    )
    return to_feature_collection(assets)


@router.post(
    "/infrastructure/within-radius",
    response_model=GeoJSONFeatureCollection,
    summary="Query within radius",
    description="Return all infrastructure assets within a given distance (meters) "
    "of a center point. Uses PostGIS ST_DWithin with geography casting "
    "for accurate metric distances.",
)
async def within_radius(query: RadiusQuery, db: AsyncSession = Depends(get_db)):
    assets = await query_within_radius(
        db,
        lng=query.lng,
        lat=query.lat,
        radius_m=query.radius_m,
        asset_type=query.asset_type,
    )
    return to_feature_collection(assets)


@router.post(
    "/infrastructure/within-polygon",
    response_model=GeoJSONFeatureCollection,
    summary="Query within drawn polygon",
    description="Return all infrastructure assets contained within an arbitrary polygon. "
    "Coordinates are [lng, lat] pairs forming a closed ring.",
)
async def within_polygon(query: PolygonQuery, db: AsyncSession = Depends(get_db)):
    assets = await query_within_polygon(
        db,
        coordinates=query.coordinates,
        asset_type=query.asset_type,
    )
    return to_feature_collection(assets)


@router.get(
    "/infrastructure/{asset_id}/nearby",
    response_model=GeoJSONFeatureCollection,
    summary="Find nearby infrastructure",
    description="Find infrastructure assets within a given radius of a specific asset. "
    "Useful for proximity and impact analysis.",
)
async def nearby_assets(
    asset_id: int,
    radius_m: float = Query(500, gt=0, le=50000, description="Search radius in meters"),
    asset_type: Optional[str] = Query(None, description="Filter neighbors by type"),
    db: AsyncSession = Depends(get_db),
):
    # Verify the reference asset exists
    ref = await db.get(Infrastructure, asset_id)
    if not ref:
        raise HTTPException(status_code=404, detail="Asset not found")

    assets = await query_nearby(
        db,
        asset_id=asset_id,
        radius_m=radius_m,
        asset_type=asset_type,
    )
    return to_feature_collection(assets)


@router.get(
    "/infrastructure/buffer-analysis",
    response_model=BufferResult,
    summary="Generate buffer zones",
    description="Create buffer polygons around infrastructure assets at a specified "
    "radius. Useful for impact zone and coverage analysis.",
)
async def buffer_analysis(
    radius_m: float = Query(100, gt=0, le=10000, description="Buffer radius in meters"),
    asset_type: Optional[str] = Query(None, description="Filter by asset type"),
    limit: int = Query(200, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    buffers = await generate_buffers(db, radius_m=radius_m, asset_type=asset_type, limit=limit)
    features = []
    for b in buffers:
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(b["buffer_geojson"]),
                "properties": {
                    "id": b["id"],
                    "name": b["name"],
                    "asset_type": b["asset_type"],
                    "buffer_radius_m": radius_m,
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "features": features,
        "buffer_radius_m": radius_m,
    }


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------


@router.get(
    "/stats",
    response_model=SpatialStats,
    summary="Spatial statistics",
    description="Aggregate statistics including asset counts by type and condition, "
    "overall bounding box, and dataset centroid.",
)
async def stats(db: AsyncSession = Depends(get_db)):
    return await get_spatial_stats(db)


# ---------------------------------------------------------------------------
# Export endpoints
# ---------------------------------------------------------------------------


@router.get(
    "/export/geojson",
    summary="Export as GeoJSON",
    description="Download the full dataset (or a filtered subset) as a GeoJSON file.",
)
async def export_geojson(
    asset_type: Optional[str] = Query(None),
    limit: int = Query(5000, ge=1, le=10000),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Infrastructure)
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await db.execute(stmt)
    assets = list(result.scalars().all())
    fc = to_feature_collection(assets)

    content = json.dumps(fc, indent=2)
    return StreamingResponse(
        io.BytesIO(content.encode()),
        media_type="application/geo+json",
        headers={"Content-Disposition": "attachment; filename=infrastructure.geojson"},
    )


@router.get(
    "/export/csv",
    summary="Export as CSV",
    description="Download the dataset as a CSV file with WKT geometry column, "
    "suitable for import into QGIS or ArcGIS.",
)
async def export_csv(
    asset_type: Optional[str] = Query(None),
    limit: int = Query(5000, ge=1, le=10000),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Infrastructure)
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await db.execute(stmt)
    assets = list(result.scalars().all())
    rows = assets_to_csv_rows(assets)

    if not rows:
        return StreamingResponse(
            io.BytesIO(b""),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=infrastructure.csv"},
        )

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=infrastructure.csv"},
    )
