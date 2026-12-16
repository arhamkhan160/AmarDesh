from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.db.database import engine

app = FastAPI()


origins = [
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/cors")
def cors():
    return {
        "message": "This is a cors enabled response"
    }


@app.get("/api/health")
async def health_check(response: Response):
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception as e:
        response.status_code = 503  # load balancers and docker healthchecks read the status, not the body
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e)
        }
