from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.jobs.scheduler import start_background_job
from app.routers import ads, businesses, internal, marketplace, reviews, sponsorships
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


app = FastAPI(title="business-service", lifespan=lifespan)
add_db_error_handlers(app)
add_metrics(app)

app.include_router(businesses.router)
app.include_router(sponsorships.router)
app.include_router(marketplace.router)
app.include_router(ads.router)
app.include_router(reviews.router)
app.include_router(internal.router)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
