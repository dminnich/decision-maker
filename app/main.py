from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, dispose_engine, engine, init_engine
from app.logging_config import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level, settings.log_output)
    init_engine(settings.database_url)

    import app.models  # noqa: F401 -- ensure all models are registered
    from app.database import engine as db_engine
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    from app.background import start_background_loop
    task = await start_background_loop(settings)

    yield

    task.cancel()
    await dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    docs_kwargs = {}
    if not settings.enable_debug_mode:
        docs_kwargs = {"docs_url": None, "redoc_url": None, "openapi_url": None}

    app = FastAPI(title="Decision Maker", version="1.0.0", lifespan=lifespan, **docs_kwargs)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    from app.routes.api import router as api_router
    from app.routes.pages import router as pages_router
    app.include_router(api_router)
    app.include_router(pages_router)

    return app


app = create_app()
