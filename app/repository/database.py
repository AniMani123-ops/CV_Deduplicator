import os
# 1. Import async_sessionmaker instead of the standard sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://postgres:your_secure_password@localhost:5432/cv_sorter"
)

engine = create_async_engine(
    DATABASE_URL, 
    echo=False,
    pool_size=10,
    max_overflow=20
)

# 2. Use async_sessionmaker. This explicitly pairs with AsyncEngine 
# and automatically tells Pylance that this factory returns an AsyncSession.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False
)

Base = declarative_base()