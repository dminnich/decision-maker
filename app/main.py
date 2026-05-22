from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.database import dispose_engine, init_engine
from app.logging_config import setup_logging


templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level, settings.log_output)
    init_engine(settings.database_url)

    from app.background import start_background_loop
    task = await start_background_loop(settings)

    yield

    task.cancel()
    await dispose_engine()


def create_app() -> FastAPI:
    app = FastAPI(title="Decision Maker", version="1.0.0", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    from app.routes.api import router as api_router
    from app.routes.pages import router as pages_router
    app.include_router(api_router)
    app.include_router(pages_router)

    return app


app = create_app()
