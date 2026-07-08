"""Health and readiness endpoints.

/health/live  -> process is up (liveness)
/health/ready -> all backing services reachable (readiness)
"""
import logging

from fastapi import APIRouter
from sqlalchemy import text

from app.core.database import AsyncSessionLocal
from app.schemas.item import HealthOut
from app.services import cache, events

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


async def _postgres_ok() -> bool:
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        return True
    except Exception as exc: 
        logger.warning("postgres health failed: %s", exc)
        return False


@router.get("/live")
async def live():
    return {"status": "ok"}


@router.get("/ready", response_model=HealthOut)
async def ready():
    pg = await _postgres_ok()
    mc = await cache.cache_ping()
    mq = await events.events_ping()
    status = "ok" if (pg and mc and mq) else "degraded"
    return HealthOut(status=status, postgres=pg, memcached=mc, rabbitmq=mq)
