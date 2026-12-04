import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config.settings import get_settings
from app.core.http.api_error import ApiError
from app.core.http.api_response import ApiResponse
from app.core.templates import templates

logger = logging.getLogger(__name__)


def _wants_json(request: Request) -> bool:
    path = request.url.path

    return "/api_" in path or path.endswith(".json") or request.method != "GET"


def register_exception_handlers(app: FastAPI, page_context: Callable[[], Awaitable[dict]]) -> None:
    """page_context supplies what the page shell (sidebar) needs, so error pages keep navigation."""

    async def _error_page(request: Request, status_code: int, message: str):
        try:
            context = await page_context()
        except Exception:
            logger.exception("Could not build page context for error page")
            context = {"groups": {}, "summaries": [], "providers": []}

        context.update(status_code=status_code, message=message, active_slug=None)

        return templates.TemplateResponse(request, "pages/error.html", context, status_code=status_code)

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError):
        if _wants_json(request):
            return ApiResponse.error(exc.status_code, exc.message, exc.errors)

        return await _error_page(request, exc.status_code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        errors = []
        for error in exc.errors():
            field = ".".join(str(part) for part in error.get("loc", []) if part != "body")
            errors.append({"field": field, "message": error.get("msg", "Invalid value")})

        return ApiResponse.error(422, "Validation failed", errors)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException):
        message = "Page not found" if exc.status_code == 404 else str(exc.detail)
        if _wants_json(request):
            return ApiResponse.error(exc.status_code, message)

        return await _error_page(request, exc.status_code, message)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s", request.url.path)
        message = f"{type(exc).__name__}: {exc}" if get_settings().is_development else "Something went wrong"
        if _wants_json(request):
            return ApiResponse.error(500, message)

        return await _error_page(request, 500, message)
