"""SQLAlchemy models with PostGIS geometry columns."""

from geoalchemy2 import Geometry
from sqlalchemy import Column, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Infrastructure(Base):
    """
    Represents a single urban infrastructure asset with a geographic location.

    Each asset has a type (water_main, power_line, transit_stop, etc.),
    a condition rating, and a PostGIS geometry stored in EPSG:4326.
    """

    __tablename__ = "infrastructure"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    asset_type = Column(String(100), nullable=False, index=True)
    condition = Column(String(50), nullable=False, default="good")
    capacity = Column(Float, nullable=True)
    material = Column(String(100), nullable=True)
    installed_year = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    geometry = Column(Geometry("GEOMETRY", srid=4326), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
