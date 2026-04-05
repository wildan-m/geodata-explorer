"""
Spatial query helpers that build PostGIS-backed SQLAlchemy queries.

All distance parameters are in meters. PostGIS geography casts handle the
conversion from SRID 4326 (degrees) to metric distances automatically.
"""

from geoalchemy2 import func as geo_func
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Infrastructure


async def query_within_bounds(
    session: AsyncSession,
    min_lng: float,
    min_lat: float,
    max_lng: float,
    max_lat: float,
    asset_type: str | None = None,
    limit: int = 500,
) -> list[Infrastructure]:
    """
    Return infrastructure assets whose geometry falls inside a bounding box.

    Uses ST_MakeEnvelope + ST_Within for an index-friendly bbox filter.
    """
    envelope = geo_func.ST_MakeEnvelope(min_lng, min_lat, max_lng, max_lat, 4326)
    stmt = select(Infrastructure).where(
        geo_func.ST_Within(Infrastructure.geometry, envelope)
    )
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def query_within_radius(
    session: AsyncSession,
    lng: float,
    lat: float,
    radius_m: float,
    asset_type: str | None = None,
    limit: int = 500,
) -> list[Infrastructure]:
    """
    Return assets within a given meter radius of a point.

    Uses ST_DWithin with a geography cast so the radius is interpreted in meters
    regardless of the coordinate system.
    """
    point = geo_func.ST_SetSRID(geo_func.ST_MakePoint(lng, lat), 4326)
    stmt = select(Infrastructure).where(
        geo_func.ST_DWithin(
            Infrastructure.geometry.cast_to("geography"),
            point.cast_to("geography"),
            radius_m,
        )
    )
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def query_within_polygon(
    session: AsyncSession,
    coordinates: list[list[float]],
    asset_type: str | None = None,
    limit: int = 500,
) -> list[Infrastructure]:
    """
    Return assets contained within an arbitrary polygon.

    Accepts a list of [lng, lat] coordinate pairs forming a closed ring.
    """
    # Build WKT polygon string from coordinate pairs
    ring = ", ".join(f"{c[0]} {c[1]}" for c in coordinates)
    wkt = f"POLYGON(({ring}))"
    polygon = geo_func.ST_GeomFromText(wkt, 4326)

    stmt = select(Infrastructure).where(
        geo_func.ST_Within(Infrastructure.geometry, polygon)
    )
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def query_nearby(
    session: AsyncSession,
    asset_id: int,
    radius_m: float = 500,
    asset_type: str | None = None,
    limit: int = 50,
) -> list[Infrastructure]:
    """
    Find infrastructure assets near a specific asset, excluding itself.

    Useful for proximity analysis — e.g. finding all transit stops within
    500m of a water main.
    """
    # Subquery: get the geometry of the reference asset
    ref = select(Infrastructure.geometry).where(Infrastructure.id == asset_id).scalar_subquery()

    stmt = (
        select(Infrastructure)
        .where(Infrastructure.id != asset_id)
        .where(
            geo_func.ST_DWithin(
                Infrastructure.geometry.cast_to("geography"),
                ref.cast_to("geography"),
                radius_m,
            )
        )
    )
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.order_by(
        geo_func.ST_Distance(
            Infrastructure.geometry.cast_to("geography"),
            ref.cast_to("geography"),
        )
    ).limit(limit)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def generate_buffers(
    session: AsyncSession,
    radius_m: float,
    asset_type: str | None = None,
    limit: int = 200,
) -> list[dict]:
    """
    Generate buffer polygons around infrastructure assets.

    Returns a list of dicts with {id, name, asset_type, buffer_geojson}.
    The buffer is computed in meters using a geography cast, then converted
    back to a geometry for GeoJSON output.
    """
    buffer_geom = func.ST_AsGeoJSON(
        geo_func.ST_Buffer(
            Infrastructure.geometry.cast_to("geography"),
            radius_m,
        ).cast_to("geometry")
    ).label("buffer_geojson")

    stmt = select(
        Infrastructure.id,
        Infrastructure.name,
        Infrastructure.asset_type,
        buffer_geom,
    )
    if asset_type:
        stmt = stmt.where(Infrastructure.asset_type == asset_type)
    stmt = stmt.limit(limit)

    result = await session.execute(stmt)
    rows = result.all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "asset_type": row.asset_type,
            "buffer_geojson": row.buffer_geojson,
        }
        for row in rows
    ]


async def get_spatial_stats(session: AsyncSession) -> dict:
    """
    Compute aggregate spatial statistics across all infrastructure assets.

    Returns counts by type and condition, the overall bounding box, and
    the dataset centroid.
    """
    # Total count
    total_result = await session.execute(select(func.count(Infrastructure.id)))
    total = total_result.scalar()

    # Count by asset_type
    type_result = await session.execute(
        select(Infrastructure.asset_type, func.count(Infrastructure.id))
        .group_by(Infrastructure.asset_type)
    )
    by_type = {row[0]: row[1] for row in type_result.all()}

    # Count by condition
    cond_result = await session.execute(
        select(Infrastructure.condition, func.count(Infrastructure.id))
        .group_by(Infrastructure.condition)
    )
    by_condition = {row[0]: row[1] for row in cond_result.all()}

    # Bounding box (extent) of all geometries
    bbox_result = await session.execute(
        select(
            func.ST_AsGeoJSON(func.ST_Extent(Infrastructure.geometry))
        )
    )
    bbox_geojson = bbox_result.scalar()

    # Centroid of the combined extent
    centroid_result = await session.execute(
        select(
            func.ST_X(func.ST_Centroid(func.ST_Collect(Infrastructure.geometry))),
            func.ST_Y(func.ST_Centroid(func.ST_Collect(Infrastructure.geometry))),
        )
    )
    centroid_row = centroid_result.one()

    return {
        "total_assets": total,
        "assets_by_type": by_type,
        "assets_by_condition": by_condition,
        "bounding_box": {
            "geojson": bbox_geojson,
        },
        "centroid": {
            "lng": centroid_row[0],
            "lat": centroid_row[1],
        },
    }
