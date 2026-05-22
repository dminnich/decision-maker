from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

engine = None
async_session_factory: async_sessionmaker[AsyncSession] | None = None


class Base(DeclarativeBase):
    pass


def init_engine(database_url: str) -> None:
    global engine, async_session_factory

    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_async_engine(database_url, connect_args=connect_args)
    async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncSession:
    assert async_session_factory is not None, "Database not initialized. Call init_engine first."
    async with async_session_factory() as session:
        yield session


async def dispose_engine() -> None:
    global engine
    if engine is not None:
        await engine.dispose()
        engine = None
