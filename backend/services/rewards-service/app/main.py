from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.jobs.scheduler import start_background_job
from app.routers import balance, catalog, internal, leaderboards
from shared.db import close_pool, init_pool
from shared.errors import add_db_error_handlers
from shared.logging_config import setup_logging
from shared.metrics import add_metrics

setup_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_pool()
    job = start_background_job()
    yield
    job.cancel()
    await close_pool()


app = FastAPI(title="rewards-service", lifespan=lifespan)
add_db_error_handlers(app)
add_metrics(app)

app.include_router(balance.router)
app.include_router(catalog.router)
app.include_router(internal.router)
app.include_router(leaderboards.router)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
