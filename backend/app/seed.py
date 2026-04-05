"""
Database seeder that populates the infrastructure table with realistic
urban asset data for a metropolitan area (Portland, OR region).

This module is designed to run once on first startup. It checks whether
data already exists before inserting, so it is safe to call on every boot.
"""

import asyncio
import random

from geoalchemy2.shape import from_shape
from shapely.geometry import LineString, Point
from sqlalchemy import func, select

from app.database import async_session, engine
from app.models import Base, Infrastructure

# Portland, OR bounding region — realistic urban coordinates
CENTER_LAT = 45.5152
CENTER_LNG = -122.6784
SPREAD_LAT = 0.06
SPREAD_LNG = 0.08

# Infrastructure type definitions with realistic attributes
ASSET_TYPES = {
    "water_main": {
        "materials": ["ductile_iron", "pvc", "cast_iron", "hdpe"],
        "conditions": ["excellent", "good", "fair", "poor", "critical"],
        "condition_weights": [0.15, 0.35, 0.25, 0.15, 0.10],
        "capacity_range": (50, 500),  # gallons per minute
        "year_range": (1955, 2023),
        "geometry": "line",
        "name_prefix": "WM",
    },
    "power_line": {
        "materials": ["aluminum", "copper", "acsr"],
        "conditions": ["excellent", "good", "fair", "poor"],
        "condition_weights": [0.20, 0.40, 0.25, 0.15],
        "capacity_range": (12, 500),  # kV
        "year_range": (1970, 2024),
        "geometry": "line",
        "name_prefix": "PL",
    },
    "transit_stop": {
        "materials": ["concrete_shelter", "steel_shelter", "bench_only", "sign_only"],
        "conditions": ["excellent", "good", "fair", "poor"],
        "condition_weights": [0.25, 0.35, 0.25, 0.15],
        "capacity_range": (20, 200),  # passengers per hour
        "year_range": (1985, 2024),
        "geometry": "point",
        "name_prefix": "TS",
    },
    "fire_hydrant": {
        "materials": ["cast_iron", "ductile_iron", "stainless_steel"],
        "conditions": ["excellent", "good", "fair", "poor", "critical"],
        "condition_weights": [0.10, 0.30, 0.30, 0.20, 0.10],
        "capacity_range": (500, 1500),  # GPM flow rate
        "year_range": (1960, 2022),
        "geometry": "point",
        "name_prefix": "FH",
    },
    "stormwater_drain": {
        "materials": ["concrete", "corrugated_metal", "pvc", "hdpe"],
        "conditions": ["excellent", "good", "fair", "poor"],
        "condition_weights": [0.15, 0.30, 0.35, 0.20],
        "capacity_range": (100, 2000),  # cubic feet per minute
        "year_range": (1965, 2023),
        "geometry": "point",
        "name_prefix": "SD",
    },
    "telecom_node": {
        "materials": ["fiber_optic", "copper", "coaxial", "wireless"],
        "conditions": ["excellent", "good", "fair"],
        "condition_weights": [0.40, 0.40, 0.20],
        "capacity_range": (100, 10000),  # Mbps
        "year_range": (2000, 2024),
        "geometry": "point",
        "name_prefix": "TN",
    },
}

# Portland street grid names for realistic naming
STREET_NAMES = [
    "Burnside", "Hawthorne", "Division", "Powell", "Belmont",
    "Alberta", "Mississippi", "Lombard", "Sandy", "MLK Jr",
    "Broadway", "Williams", "Vancouver", "Interstate", "Killingsworth",
    "Fremont", "Glisan", "Stark", "Morrison", "Alder",
    "Oak", "Everett", "Davis", "Couch", "Lovejoy",
    "Northrup", "Pettygrove", "Quimby", "Raleigh", "Savier",
    "Thurman", "Upshur", "Vaughn", "Wilson", "Yeon",
]

DISTRICTS = [
    "Pearl", "NW Industrial", "Lloyd", "Buckman", "Sunnyside",
    "Hawthorne", "Division", "Alberta Arts", "Mississippi", "St. Johns",
    "Sellwood", "Brooklyn", "Foster-Powell", "Montavilla", "Cully",
    "Woodstock", "Richmond", "Kerns", "Irvington", "Eliot",
]


def _random_point() -> Point:
    """Generate a random point within the Portland metro region."""
    lat = CENTER_LAT + random.uniform(-SPREAD_LAT, SPREAD_LAT)
    lng = CENTER_LNG + random.uniform(-SPREAD_LNG, SPREAD_LNG)
    return Point(lng, lat)


def _random_line() -> LineString:
    """Generate a short random linestring (representing a pipe segment or cable run)."""
    start = _random_point()
    # Lines run 200-800m in a roughly consistent direction
    dx = random.uniform(0.001, 0.005) * random.choice([-1, 1])
    dy = random.uniform(0.001, 0.005) * random.choice([-1, 1])
    segments = random.randint(2, 5)
    coords = [(start.x, start.y)]
    for _ in range(segments):
        last = coords[-1]
        jitter_x = random.uniform(-0.0005, 0.0005)
        jitter_y = random.uniform(-0.0005, 0.0005)
        coords.append((last[0] + dx / segments + jitter_x, last[1] + dy / segments + jitter_y))
    return LineString(coords)


def _generate_asset(asset_type: str, index: int) -> Infrastructure:
    """Create a single Infrastructure record with realistic attributes."""
    spec = ASSET_TYPES[asset_type]

    if spec["geometry"] == "point":
        geom = _random_point()
    else:
        geom = _random_line()

    condition = random.choices(spec["conditions"], weights=spec["condition_weights"], k=1)[0]
    material = random.choice(spec["materials"])
    year = random.randint(*spec["year_range"])
    capacity = round(random.uniform(*spec["capacity_range"]), 1)
    street = random.choice(STREET_NAMES)
    district = random.choice(DISTRICTS)

    return Infrastructure(
        name=f"{spec['name_prefix']}-{district[:3].upper()}-{index:04d}",
        asset_type=asset_type,
        condition=condition,
        capacity=capacity,
        material=material,
        installed_year=year,
        description=f"{asset_type.replace('_', ' ').title()} on {street} in {district} district",
        geometry=from_shape(geom, srid=4326),
    )


async def seed_database():
    """
    Populate the database with urban infrastructure assets.

    Generates a realistic distribution: more common assets (hydrants, drains)
    have higher counts, while large infrastructure (power lines) has fewer.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        # Skip if data already exists
        count = await session.execute(select(func.count(Infrastructure.id)))
        if count.scalar() > 0:
            print("Database already seeded, skipping.")
            return

        counts = {
            "water_main": 120,
            "power_line": 80,
            "transit_stop": 95,
            "fire_hydrant": 150,
            "stormwater_drain": 130,
            "telecom_node": 60,
        }

        assets = []
        for asset_type, n in counts.items():
            for i in range(n):
                assets.append(_generate_asset(asset_type, i))

        session.add_all(assets)
        await session.commit()
        print(f"Seeded {len(assets)} infrastructure assets.")


if __name__ == "__main__":
    asyncio.run(seed_database())
