"""Memcached integration.

Read-through cache for single items and the item list. We use aiomcache
(async client). Cache failures are swallowed and logged — the cache is an
optimization, never a hard dependency for correctness.
"""
import json
import logging
from datetime import datetime
from decimal import Decimal
from typing import Any

import aiomcache

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_client: aiomcache.Client | None = None


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Not serializable: {type(obj)}")


def get_client() -> aiomcache.Client:
    global _client
    if _client is None:
        _client = aiomcache.Client(
            settings.memcached_host, settings.memcached_port, pool_size=4
        )
    return _client


async def cache_get(key: str) -> Any | None:
    try:
        raw = await get_client().get(key.encode())
        if raw is None:
            return None
        logger.debug("cache HIT %s", key)
        return json.loads(raw.decode())
    except Exception as exc:  
        logger.warning("cache_get failed for %s: %s", key, exc)
        return None


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    try:
        payload = json.dumps(value, default=_json_default).encode()
        await get_client().set(
            key.encode(), payload, exptime=ttl or settings.cache_ttl_seconds
        )
        logger.debug("cache SET %s", key)
    except Exception as exc: 
        logger.warning("cache_set failed for %s: %s", key, exc)


async def cache_delete(*keys: str) -> None:
    for key in keys:
        try:
            await get_client().delete(key.encode())
            logger.debug("cache DEL %s", key)
        except Exception as exc:  
            logger.warning("cache_delete failed for %s: %s", key, exc)


async def cache_ping() -> bool:
    try:
        await get_client().version()
        return True
    except Exception: 
        return False


# --- key helpers -----------------------------------------------------------
def item_key(item_id: int) -> str:
    return f"item:{item_id}"


LIST_KEY = "items:list"
