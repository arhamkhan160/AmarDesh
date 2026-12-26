"""Bad input that only Postgres catches (an unknown enum value, a missing foreign key, a
duplicate) is the caller's mistake: answer 4xx, not a bare 500."""

import asyncpg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

_STATUS = {
    asyncpg.DataError: (422, "One of the values is not valid."),
    asyncpg.ForeignKeyViolationError: (422, "Something this refers to does not exist."),
    asyncpg.CheckViolationError: (422, "One of the values is not allowed."),
    asyncpg.UniqueViolationError: (409, "That already exists."),
}


def add_db_error_handlers(app: FastAPI) -> None:
    for exc_type, (status, detail) in _STATUS.items():

        async def handler(_request: Request, _exc: Exception, status=status, detail=detail) -> JSONResponse:
            return JSONResponse({"detail": detail}, status_code=status)

        app.add_exception_handler(exc_type, handler)
