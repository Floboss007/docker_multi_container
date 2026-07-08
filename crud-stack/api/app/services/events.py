"""RabbitMQ event publishing.

The API publishes domain events (item.created / item.updated / item.deleted)
to a topic exchange. A separate worker process consumes them. Publishing uses
a single shared robust connection created at startup.
"""
import json
import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import aio_pika
from aio_pika.abc import AbstractRobustConnection

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_connection: AbstractRobustConnection | None = None
_channel: aio_pika.abc.AbstractChannel | None = None
_exchange: aio_pika.abc.AbstractExchange | None = None


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Not serializable: {type(obj)}")


async def connect() -> None:
    """Open a robust connection + declare the topic exchange. Idempotent."""
    global _connection, _channel, _exchange
    if _connection and not _connection.is_closed:
        return
    _connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    _channel = await _connection.channel(publisher_confirms=True)
    _exchange = await _channel.declare_exchange(
        settings.rabbitmq_exchange,
        aio_pika.ExchangeType.TOPIC,
        durable=True,
    )
    logger.info("RabbitMQ publisher connected, exchange=%s", settings.rabbitmq_exchange)


async def close() -> None:
    global _connection
    if _connection and not _connection.is_closed:
        await _connection.close()
        logger.info("RabbitMQ publisher connection closed")


async def publish_event(routing_key: str, payload: dict[str, Any]) -> None:
    """Publish a JSON event. Never raises into the request path."""
    try:
        if _exchange is None:
            await connect()
        assert _exchange is not None
        body = json.dumps(
            {
                "event": routing_key,
                "emitted_at": datetime.now(timezone.utc).isoformat(),
                "data": payload,
            },
            default=_json_default,
        ).encode()
        message = aio_pika.Message(
            body=body,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            content_type="application/json",
        )
        await _exchange.publish(message, routing_key=routing_key)
        logger.info("published %s", routing_key)
    except Exception as exc:  # noqa: BLE001
        logger.error("publish_event failed for %s: %s", routing_key, exc)


async def events_ping() -> bool:
    try:
        if _connection is None or _connection.is_closed:
            await connect()
        return _connection is not None and not _connection.is_closed
    except Exception:  # noqa: BLE001
        return False
