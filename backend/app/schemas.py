"""Pydantic schemas for request validation and response serialization."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------


class BoundingBoxQuery(BaseModel):
    """Axis-aligned bounding box defined by southwest and northeast corners."""

    min_lng: float = Field(..., ge=-180, le=180, description="Southwest longitude")
    min_lat: float = Field(..., ge=-90, le=90, description="Southwest latitude")
    max_lng: float = Field(..., ge=-180, le=180, description="Northeast longitude")
    max_lat: float = Field(..., ge=-90, le=90, description="Northeast latitude")
    asset_type: Optional[str] = Field(None, description="Filter by infrastructure type")


class RadiusQuery(BaseModel):
    """Circle query defined by a center point and radius in meters."""

    lng: float = Field(..., ge=-180, le=180, description="Center longitude")
    lat: float = Field(..., ge=-90, le=90, description="Center latitude")
    radius_m: float = Field(
        ..., gt=0, le=50000, description="Search radius in meters"
    )
    asset_type: Optional[str] = Field(None, description="Filter by infrastructure type")


class PolygonQuery(BaseModel):
    """
    Arbitrary polygon for spatial containment queries.

    Coordinates follow the GeoJSON convention: an array of [lng, lat] pairs
    forming a closed ring (first and last coordinate must match).
    """

    coordinates: list[list[float]] = Field(
        ...,
        min_length=4,
        description="Ring of [lng, lat] pairs (closed — first == last)",
    )
    asset_type: Optional[str] = Field(None, description="Filter by infrastructure type")


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------


class InfrastructureProperties(BaseModel):
    """Non-geometry properties of an infrastructure asset."""

    id: int
    name: str
    asset_type: str
    condition: str
    capacity: Optional[float] = None
    material: Optional[str] = None
    installed_year: Optional[int] = None
    description: Optional[str] = None


class GeoJSONFeature(BaseModel):
    """A single GeoJSON Feature."""

    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any]
    properties: InfrastructureProperties


class GeoJSONFeatureCollection(BaseModel):
    """Standard GeoJSON FeatureCollection wrapping query results."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[GeoJSONFeature]
    total_count: int = Field(description="Total features matching the query")


class BufferFeature(BaseModel):
    """A buffer polygon generated around an infrastructure asset."""

    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any]
    properties: dict[str, Any]


class BufferResult(BaseModel):
    """Collection of buffer polygons for visualization."""

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[BufferFeature]
    buffer_radius_m: float


class SpatialStats(BaseModel):
    """Aggregate spatial statistics for the dataset."""

    total_assets: int
    assets_by_type: dict[str, int]
    assets_by_condition: dict[str, int]
    bounding_box: dict[str, float]
    centroid: dict[str, float]
