"""Application configuration, loaded from environment variables.

Every service (Postgres, Memcached, RabbitMQ) is reached by its DNS name.
On Docker Compose that name is the service key; on the manual `docker run`
network it is the `--name` you give each container. Either way the app code
does not change — only the environment variables do.
"""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    app_name: str = "CRUD Stack API"
    environment: str = Field(default="development")
    log_level: str = Field(default="INFO")

    # --- Postgres ---
    postgres_host: str = Field(default="postgres")
    postgres_port: int = Field(default=5432)
    postgres_db: str = Field(default="appdb")
    postgres_user: str = Field(default="appuser")
    postgres_password: str = Field(default="appsecret")

    # --- Memcached ---
    memcached_host: str = Field(default="memcached")
    memcached_port: int = Field(default=11211)
    cache_ttl_seconds: int = Field(default=60)

    # --- RabbitMQ ---
    rabbitmq_host: str = Field(default="rabbitmq")
    rabbitmq_port: int = Field(default=5672)
    rabbitmq_user: str = Field(default="guest")
    rabbitmq_password: str = Field(default="guest")
    rabbitmq_exchange: str = Field(default="app.events")

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy URL (asyncpg driver)."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def database_url_sync(self) -> str:
        """Sync URL for Alembic migrations (psycopg driver)."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def rabbitmq_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}/"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
