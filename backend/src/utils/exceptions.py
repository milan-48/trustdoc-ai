import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.schemas.common_schema import ApiResponse

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Raise for expected failures whose message is safe to show to the user."""

    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def error_response(status_code: int, message: str) -> JSONResponse:
    body = ApiResponse[None](success=False, message=message)
    return JSONResponse(status_code=status_code, content=body.model_dump())


def format_validation_errors(error: RequestValidationError) -> str:
    details = []
    for item in error.errors():
        if item["type"] == "json_invalid":
            details.append("body: Invalid JSON")
            continue
        # Skip the "body"/"query" prefix so the message names the field the user sent.
        field = ".".join(str(part) for part in item["loc"][1:]) or str(item["loc"][0])
        details.append(f"{field}: {item['msg']}")
    return "Invalid request. " + "; ".join(details)


async def handle_app_exception(request: Request, error: AppException) -> JSONResponse:
    return error_response(error.status_code, error.message)


async def handle_http_exception(request: Request, error: StarletteHTTPException) -> JSONResponse:
    return error_response(error.status_code, str(error.detail))


async def handle_validation_exception(request: Request, error: RequestValidationError) -> JSONResponse:
    return error_response(status.HTTP_422_UNPROCESSABLE_CONTENT, format_validation_errors(error))


async def catch_unexpected_exceptions(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    # A middleware rather than an Exception handler: Starlette runs Exception handlers
    # outside CORSMiddleware, so the browser would see a CORS failure instead of this message.
    try:
        return await call_next(request)
    except Exception:
        # Log the full traceback server-side only; the client gets a generic message.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, "An unexpected error occurred")


def register_exception_handlers(app: FastAPI) -> None:
    """Call before adding CORSMiddleware so CORS wraps the error middleware."""
    app.middleware("http")(catch_unexpected_exceptions)
    app.add_exception_handler(AppException, handle_app_exception)
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_exception)
