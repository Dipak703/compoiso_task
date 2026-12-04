from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from app.config.settings import get_settings
from app.core.http.handlers import register_exception_handlers
from app.core.logging.logger import setup_logging
from app.database.db import open_pool
from app.modules.chat.chat_router import router as chat_router
from app.modules.generate.generate_router import router as generate_router
from app.modules.guides.guides_router import page_context
from app.modules.guides.guides_router import router as guides_router
from app.modules.guides.guides_service import init_guides
from app.modules.guides.guides_store import FileGuideStore, PostgresGuideStore
from app.modules.health.health_router import router as health_router

STATIC_DIR = Path(__file__).resolve().parent / "static"
CSP = (
    "default-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level)
    database_url = settings.database_url.get_secret_value()
    pool = await open_pool(database_url) if database_url else None
    init_guides(PostgresGuideStore(pool) if pool else FileGuideStore())
    yield
    if pool:
        await pool.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="OAuth Pathfinder",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Content-Security-Policy", CSP)
        if settings.is_production:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

        return response

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    register_exception_handlers(app, page_context)
    app.include_router(health_router)
    app.include_router(guides_router)
    app.include_router(generate_router)
    app.include_router(chat_router)

    return app


app = create_app()
