from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings


# Create Async SQLAlchemy engine
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=settings.DEBUG
)


# Create async session factory
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)


# Base class for all models
Base = declarative_base()


# Dependency for FastAPI routes
async def get_db():
    async with SessionLocal() as db:
        try:
            yield db
        except SQLAlchemyError:
            await db.rollback()
            raise