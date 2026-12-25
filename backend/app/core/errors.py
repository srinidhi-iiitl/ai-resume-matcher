from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.core.logging import get_logger

logger = get_logger("errors")


class ResAiError(Exception):
    """Base application exception with HTTP status and safe public message."""

    def __init__(self, message: str, status_code: int = 400, code: str = "bad_request"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class FileValidationError(ResAiError):
    def __init__(self, message: str):
        super().__init__(message, status_code=400, code="invalid_file")


class AuthenticationError(ResAiError):
    def __init__(self, message: str = "Authentication required"):
        super().__init__(message, status_code=401, code="unauthorized")


class NotFoundError(ResAiError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404, code="not_found")


class RateLimitError(ResAiError):
    def __init__(
        self,
        message: str = "Too many requests. Please try again later.",
        retry_after_seconds: int | None = None,
    ):
        super().__init__(message, status_code=429, code="rate_limited")
        self.retry_after_seconds = retry_after_seconds


class ExternalServiceError(ResAiError):
    def __init__(self, message: str = "External AI service is currently unavailable."):
        super().__init__(message, status_code=503, code="service_unavailable")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ResAiError)
    async def resai_error_handler(request: Request, exc: ResAiError):
        logger.warning(
            "Application error",
            extra={"extra_data": {"code": exc.code, "status": exc.status_code, "path": str(request.url.path)}},
        )
        headers = {}
        if isinstance(exc, RateLimitError) and exc.retry_after_seconds:
            headers["Retry-After"] = str(exc.retry_after_seconds)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
            headers=headers or None,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(loc) for loc in err.get("loc", [])), "message": err.get("msg", "Invalid value")}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Invalid request payload.",
                    "details": details,
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        # Production-safe: log internally, never leak stack trace or internal paths to client
        logger.error(
            "Unhandled server exception",
            exc_info=exc,
            extra={"extra_data": {"path": str(request.url.path)}},
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "An unexpected error occurred while processing your request.",
                }
            },
        )
