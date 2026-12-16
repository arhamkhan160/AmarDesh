"""§10.5 — Redemption Flow."""

from uuid import UUID

import asyncpg
from fastapi import HTTPException

from app.repositories import catalog_repo
from app.services.notification_client import notify


async def redeem(conn: asyncpg.Connection, user_id: UUID, catalog_item_id: UUID) -> asyncpg.Record:
    item = await catalog_repo.get_catalog_item(conn, catalog_item_id)
    if item is None or not item["is_active"]:
        raise HTTPException(status_code=404, detail="Catalog item not found")

    async with conn.transaction():
        spent = await catalog_repo.spend_points(conn, user_id, item["points_cost"])
        if not spent:
            raise HTTPException(status_code=409, detail="Insufficient points")

        if item["stock_remaining"] is not None:
            reserved = await catalog_repo.decrement_stock(conn, catalog_item_id)
            if not reserved:
                # Stock ran out between the check above and now — refund and 409.
                await catalog_repo.refund_points(conn, user_id, item["points_cost"])
                raise HTTPException(status_code=409, detail="Out of stock")

        redemption = await catalog_repo.create_redemption(conn, user_id, catalog_item_id, item["points_cost"])

    await notify(user_id, "redemption_confirmed", payload={"redemption_code": redemption["redemption_code"]})
    return redemption


async def expire_stale_redemptions(conn: asyncpg.Connection) -> int:
    """§10.5 step 4: unfulfilled codes past `valid_until` are marked expired
    and — deliberately — refund the spent points."""
    stale = await catalog_repo.list_expirable_redemptions(conn)
    for redemption in stale:
        async with conn.transaction():
            await catalog_repo.mark_expired(conn, redemption["id"])
            await catalog_repo.refund_points(conn, redemption["user_id"], redemption["points_spent"])
        await notify(redemption["user_id"], "redemption_expired")
    return len(stale)
