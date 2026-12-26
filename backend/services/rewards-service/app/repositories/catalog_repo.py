"""§4.4/§10.5 — reward_catalog + reward_redemptions."""

import secrets
from typing import Optional
from uuid import UUID

import asyncpg


async def list_catalog(conn: asyncpg.Connection, jurisdiction_scope_id: Optional[UUID]) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        select * from reward_catalog
        where is_active = true
          and (stock_remaining is null or stock_remaining > 0)
          and (valid_until is null or valid_until > now())
          and (jurisdiction_scope_id is null or jurisdiction_scope_id = $1)
        order by points_cost asc
        """,
        jurisdiction_scope_id,
    )


async def get_catalog_item(conn: asyncpg.Connection, catalog_item_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        "select * from reward_catalog where id = $1 and (valid_until is null or valid_until > now())", catalog_item_id
    )


async def decrement_stock(conn: asyncpg.Connection, catalog_item_id: UUID) -> bool:
    row = await conn.fetchrow(
        """
        update reward_catalog
        set stock_remaining = stock_remaining - 1
        where id = $1 and (stock_remaining is null or stock_remaining > 0)
        returning id
        """,
        catalog_item_id,
    )
    return row is not None


async def spend_points(conn: asyncpg.Connection, user_id: UUID, amount: int) -> bool:
    row = await conn.fetchrow(
        """
        update profiles
        set points_balance = points_balance - $2, updated_at = now()
        where id = $1 and points_balance >= $2
        returning id
        """,
        user_id,
        amount,
    )
    return row is not None


async def refund_points(conn: asyncpg.Connection, user_id: UUID, amount: int) -> None:
    await conn.execute(
        "update profiles set points_balance = points_balance + $2, updated_at = now() where id = $1",
        user_id,
        amount,
    )


async def create_redemption(conn: asyncpg.Connection, user_id: UUID, catalog_item_id: UUID, points_spent: int) -> asyncpg.Record:
    code = secrets.token_hex(4).upper()
    return await conn.fetchrow(
        """
        insert into reward_redemptions (user_id, catalog_item_id, points_spent, redemption_code)
        values ($1, $2, $3, $4)
        returning *
        """,
        user_id,
        catalog_item_id,
        points_spent,
        code,
    )


async def list_expirable_redemptions(conn: asyncpg.Connection) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        select r.* from reward_redemptions r
        join reward_catalog c on c.id = r.catalog_item_id
        where r.status = 'reserved' and c.valid_until is not null and c.valid_until < now()
        """
    )


async def mark_expired(conn: asyncpg.Connection, redemption_id: UUID) -> None:
    await conn.execute("update reward_redemptions set status = 'expired' where id = $1", redemption_id)
