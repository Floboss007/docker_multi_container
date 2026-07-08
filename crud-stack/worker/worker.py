"""RabbitMQ worker.

Consumes item.* domain events published by the API and processes them. In this
reference stack the "processing" is just structured logging plus a simulated
side effect (e.g. what a real system would use to send email, update a search
index, or write an audit log). It demonstrates the full publish->consume path.

Design notes:
  * Uses a durable topic exchange + a durable named queue bound to `item.*`.
  * Manual acks: a message is only acked after successful handling, so a crash
    mid-processing redelivers rather than dropping the event.
  * connect_robust auto-reconnects if RabbitMQ restarts.
"""
import asyncio
import json
import logging
import os
import signal
import sys

import aio_pika

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)-8s | worker | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("worker")

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")
EXCHANGE_NAME = os.getenv("RABBITMQ_EXCHANGE", "app.events")
QUEUE_NAME = os.getenv("RABBITMQ_QUEUE", "item.events.worker")
BINDING_KEY = os.getenv("RABBITMQ_BINDING_KEY", "item.*")

RABBITMQ_URL = (
    f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}:{RABBITMQ_PORT}/"
)


async def handle_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process(requeue=True):  # auto-ack on success, requeue on error
        try:
            payload = json.loads(message.body.decode())
        except json.JSONDecodeError:
            logger.error("dropping non-JSON message: %r", message.body[:200])
            return

        event = payload.get("event", message.routing_key)
        data = payload.get("data", {})

        # --- simulated side effect --------------------------------------
        if event == "item.created":
            logger.info("NEW item #%s '%s' — (would send welcome email / index it)",
                        data.get("id"), data.get("name"))
        elif event == "item.updated":
            logger.info("UPDATED item #%s '%s' — (would refresh search index)",
                        data.get("id"), data.get("name"))
        elif event == "item.deleted":
            logger.info("DELETED item #%s — (would purge from index / audit log)",
                        data.get("id"))
        else:
            logger.info("unhandled event %s: %s", event, data)

        # Simulate work; if this raised, the context manager would requeue.
        await asyncio.sleep(0.1)


async def main() -> None:
    logger.info("connecting to RabbitMQ at %s:%s ...", RABBITMQ_HOST, RABBITMQ_PORT)
    connection = await aio_pika.connect_robust(RABBITMQ_URL)

    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)

    exchange = await channel.declare_exchange(
        EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True
    )
    queue = await channel.declare_queue(QUEUE_NAME, durable=True)
    await queue.bind(exchange, routing_key=BINDING_KEY)

    logger.info(
        "ready — consuming '%s' from exchange '%s' (queue '%s')",
        BINDING_KEY, EXCHANGE_NAME, QUEUE_NAME,
    )

    # Graceful shutdown on SIGTERM/SIGINT.
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    await queue.consume(handle_message)
    await stop.wait()

    logger.info("shutting down ...")
    await connection.close()


if __name__ == "__main__":
    asyncio.run(main())
