"""
Urban Infrastructure Analyzer — FastAPI application entry point.

Provides a REST API for spatial queries against urban infrastructure data
stored in PostGIS. All spatial endpoints return GeoJSON FeatureCollections.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.models import Base
from app.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables and enable PostGIS on startup."""
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Urban Infrastructure Analyzer",
    description=(
        "Geospatial REST API for querying, analyzing, and exporting urban "
        "infrastructure data. Backed by PostGIS with support for buffer analysis, "
        "proximity search, bounding-box queries, and polygon containment tests."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow the React frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["system"])
async def health_check():
    """Liveness probe for container orchestration."""
    return {"status": "ok"}
