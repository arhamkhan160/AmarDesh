from uuid import UUID

import asyncpg


async def create(conn: asyncpg.Connection, business_id: UUID, document_type: str, file_url: str) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into business_documents (business_id, document_type, file_url)
        values ($1, $2, $3)
        returning *
        """,
        business_id,
        document_type,
        file_url,
    )
