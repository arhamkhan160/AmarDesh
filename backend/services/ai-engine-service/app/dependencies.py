from typing import AsyncIterator

import asyncpg

from shared.db import acquire


async def get_conn() -> AsyncIterator[asyncpg.Connection]:
    async with acquire() as conn:
        yield conn
