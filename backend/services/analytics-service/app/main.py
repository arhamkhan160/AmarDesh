from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routers import analytics
from shared.db import close_pool, init_pool
from shared.errors import add_db_error_handlers
from shared.logging_config import setup_logging

setup_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_pool()
    yield
    await close_pool()


app = FastAPI(title="analytics-service", lifespan=lifespan)
add_db_error_handlers(app)

app.include_router(analytics.router)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
