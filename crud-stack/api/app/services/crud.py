"""Business/repository layer for Item CRUD.

This layer is where the three backing services come together for each operation:

  READ   -> try Memcached first (read-through); on miss, hit Postgres and
            populate the cache.
  WRITE  -> write to Postgres, invalidate the affected cache keys, then publish
            a domain event to RabbitMQ.

Keeping this logic in one place (rather than in the router) means the caching
and eventing rules are consistent and testable.
"""
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.item import Item
from app.schemas.item import ItemCreate, ItemOut, ItemUpdate
from app.services import cache, events

logger = logging.getLogger(__name__)


def _to_out(item: Item) -> ItemOut:
    return ItemOut.model_validate(item)


async def list_items(db: AsyncSession) -> list[ItemOut]:
    cached = await cache.cache_get(cache.LIST_KEY)
    if cached is not None:
        return [ItemOut.model_validate(row) for row in cached]

    result = await db.execute(select(Item).order_by(Item.id))
    items = [_to_out(i) for i in result.scalars().all()]

    await cache.cache_set(
        cache.LIST_KEY, [i.model_dump(mode="json") for i in items]
    )
    return items


async def get_item(db: AsyncSession, item_id: int) -> ItemOut | None:
    key = cache.item_key(item_id)
    cached = await cache.cache_get(key)
    if cached is not None:
        return ItemOut.model_validate(cached)

    item = await db.get(Item, item_id)
    if item is None:
        return None

    out = _to_out(item)
    await cache.cache_set(key, out.model_dump(mode="json"))
    return out


async def create_item(db: AsyncSession, data: ItemCreate) -> ItemOut:
    item = Item(**data.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)

    out = _to_out(item)
    # New row invalidates the list; publish event.
    await cache.cache_delete(cache.LIST_KEY)
    await events.publish_event("item.created", out.model_dump(mode="json"))
    return out


async def update_item(
    db: AsyncSession, item_id: int, data: ItemUpdate
) -> ItemOut | None:
    item = await db.get(Item, item_id)
    if item is None:
        return None

    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(item, field, value)

    await db.commit()
    await db.refresh(item)

    out = _to_out(item)
    await cache.cache_delete(cache.item_key(item_id), cache.LIST_KEY)
    await events.publish_event("item.updated", out.model_dump(mode="json"))
    return out


async def delete_item(db: AsyncSession, item_id: int) -> bool:
    item = await db.get(Item, item_id)
    if item is None:
        return False

    await db.delete(item)
    await db.commit()

    await cache.cache_delete(cache.item_key(item_id), cache.LIST_KEY)
    await events.publish_event("item.deleted", {"id": item_id})
    return True
