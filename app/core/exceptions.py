"""Unified exception handling and API response format."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppException(Exception):
    """Base application exception with status code and error details.

    All API errors should raise or derive from this class.
    """

    def __init__(
        self,
        code: int = 400,
        message: str = "Bad Request",
        data: Any = None,
    ) -> None:
        self.code = code
        self.message = message
        self.data = data
        super().__init__(self.message)


class BadRequestException(AppException):
    """400 Bad Request."""

    def __init__(self, message: str = "Bad Request", data: Any = None) -> None:
        super().__init__(code=400, message=message, data=data)


class UnauthorizedException(AppException):
    """401 Unauthorized."""

    def __init__(self, message: str = "Unauthorized", data: Any = None) -> None:
        super().__init__(code=401, message=message, data=data)


class ForbiddenException(AppException):
    """403 Forbidden."""

    def __init__(self, message: str = "Forbidden", data: Any = None) -> None:
        super().__init__(code=403, message=message, data=data)


class NotFoundException(AppException):
    """404 Not Found."""

    def __init__(self, message: str = "Not Found", data: Any = None) -> None:
        super().__init__(code=404, message=message, data=data)


class ConflictException(AppException):
    """409 Conflict."""

    def __init__(self, message: str = "Conflict", data: Any = None) -> None:
        super().__init__(code=409, message=message, data=data)


class TooManyRequestsException(AppException):
    """429 Too Many Requests."""

    def __init__(self, message: str = "Too Many Requests", data: Any = None) -> None:
        super().__init__(code=429, message=message, data=data)


def success_response(data: Any = None, message: str = "success") -> Dict[str, Any]:
    """Build a successful API response.

    Args:
        data: The response payload (can be dict, list, or None).
        message: A human-readable success message.

    Returns:
        A dict with the unified response format: {code, message, data}.
    """
    return {"code": 0, "message": message, "data": data}


def error_response(code: int, message: str, data: Any = None) -> Dict[str, Any]:
    """Build an error API response.

    Args:
        code: The error code (matches HTTP status codes).
        message: A human-readable error description.
        data: Optional additional error details.

    Returns:
        A dict with the unified response format: {code, message, data}.
    """
    return {"code": code, "message": message, "data": data}


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle AppException and return unified JSON error response."""
    return JSONResponse(
        status_code=exc.code,
        content=error_response(code=exc.code, message=exc.message, data=exc.data),
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unhandled exceptions and return a 500 error response."""
    return JSONResponse(
        status_code=500,
        content=error_response(code=500, message="Internal Server Error"),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on a FastAPI application instance.

    Should be called during application startup.

    Args:
        app: The FastAPI application instance.
    """
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
