from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.routers import categories, issues, jurisdictions, media, review_queue, users
from shared.db import close_pool, init_pool
from shared.errors import add_db_error_handlers
from shared.logging_config import setup_logging
from shared.metrics import add_metrics

setup_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_pool()
    yield
    await close_pool()


app = FastAPI(title="issues-service", lifespan=lifespan)
add_db_error_handlers(app)
add_metrics(app)

app.include_router(categories.router)
app.include_router(jurisdictions.router)
app.include_router(issues.router)
app.include_router(review_queue.router)
app.include_router(media.router)
app.include_router(users.router)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
