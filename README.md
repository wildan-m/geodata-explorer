# Urban Infrastructure Analyzer

A geospatial analysis platform for urban infrastructure data. Query, visualize, and export spatial relationships between infrastructure assets — water mains, power lines, transit stops, and more — using interactive maps and a PostGIS-powered REST API.

## Features

- **Spatial Queries**: Buffer analysis, proximity search, bounding-box filtering, and point-in-polygon tests against infrastructure datasets
- **Interactive Map**: Draw regions on a Leaflet map to query infrastructure within an area, with real-time GeoJSON rendering
- **REST API**: Full OpenAPI-documented endpoints returning GeoJSON feature collections
- **Export**: Download query results as GeoJSON or CSV for use in GIS tools or spreadsheets
- **PostGIS Backend**: All spatial operations run server-side via PostGIS for accuracy and performance

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────┐
│  React +     │────▶│  FastAPI      │────▶│  PostGIS │
│  Leaflet     │◀────│  REST API    │◀────│  (pg)    │
└─────────────┘     └──────────────┘     └──────────┘
```

The frontend sends spatial query parameters (bounding box, drawn polygon, center + radius) to the API. The API translates these into PostGIS spatial SQL (ST_Within, ST_DWithin, ST_Intersects, ST_Buffer) and returns GeoJSON feature collections. The frontend renders results on the map and provides export controls.

## Quick Start

```bash
docker-compose up --build
```

- **Frontend**: http://localhost:3000
- **API docs**: http://localhost:8000/docs
- **API**: http://localhost:8000/api/v1/

On first startup, the database is seeded with infrastructure data for the configured region.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/infrastructure` | List infrastructure with optional type filter |
| POST | `/api/v1/infrastructure/within-bounds` | Query within a bounding box |
| POST | `/api/v1/infrastructure/within-radius` | Query within radius of a point |
| POST | `/api/v1/infrastructure/within-polygon` | Query within a drawn polygon |
| GET | `/api/v1/infrastructure/{id}/nearby` | Find infrastructure near a given asset |
| GET | `/api/v1/infrastructure/buffer-analysis` | Generate buffer zones around assets |
| GET | `/api/v1/export/geojson` | Export filtered results as GeoJSON |
| GET | `/api/v1/export/csv` | Export filtered results as CSV |
| GET | `/api/v1/stats` | Spatial statistics and aggregations |

## Configuration

Environment variables (set in `docker-compose.yml` or `.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://gia:gia@db:5432/infrastructure` | PostGIS connection string |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed CORS origins |
| `DEFAULT_SRID` | `4326` | Spatial reference system |

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy + GeoAlchemy2, asyncpg
- **Database**: PostgreSQL 16 + PostGIS 3.4
- **Frontend**: React 18, Leaflet, react-leaflet
- **Infrastructure**: Docker, docker-compose

## Development

Run the backend locally (requires a PostGIS instance):

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run the frontend locally:

```bash
cd frontend
npm install
npm start
```

## License

MIT
