from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_url: str
    db_url_sync: str
    secrete_key: str
    algorithm : str
    access_key_expire_minutes: int

    model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_settings():
    return Settings()


DB_URL = get_settings().db_url

Base = declarative_base()

db_engine = create_async_engine(DB_URL, echo = False)

async_session_local = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

async def get_db_session():
    
    db = async_session_local()
    try:
        yield db
    finally:
        await db.close()


sync_engine = create_engine(get_settings().db_url_sync, future=True)
SyncSession = sessionmaker(bind=sync_engine)