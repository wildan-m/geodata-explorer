"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration for the Urban Infrastructure Analyzer backend."""

    database_url: str = "postgresql+asyncpg://gia:gia@localhost:5432/infrastructure"
    cors_origins: str = "http://localhost:3000"
    default_srid: int = 4326

    # Pagination
    max_page_size: int = 5000
    default_page_size: int = 500

    class Config:
        env_file = ".env"


settings = Settings()
