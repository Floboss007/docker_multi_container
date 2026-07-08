"""FastAPI application entrypoint."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.routers import health, items
from app.services import events

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await events.connect()
    except Exception as exc: 
        logger.warning("RabbitMQ not ready at startup: %s", exc)
    logger.info("%s started (env=%s)", settings.app_name, settings.environment)
    yield
    # Shutdown
    await events.close()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(items.router)


@app.get("/")
async def root():
    return {"service": settings.app_name, "docs": "/docs"}
