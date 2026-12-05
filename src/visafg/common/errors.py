"""Stable machine-readable error codes and the API error type."""
from __future__ import annotations

from typing import Any


class ApiError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400, details: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


def unauthorized(message: str = "Authentication required.") -> ApiError:
    return ApiError("AUTH_REQUIRED", message, 401)


def forbidden(message: str = "This action is not allowed for the caller's scope.") -> ApiError:
    return ApiError("FORBIDDEN_SCOPE", message, 403)


def not_found(what: str = "Resource") -> ApiError:
    return ApiError("REQUEST_NOT_FOUND" if what == "Request" else "NOT_FOUND", f"{what} not found.", 404)


def invalid(message: str, code: str = "VALIDATION_ERROR", details: Any = None) -> ApiError:
    return ApiError(code, message, 422, details)


def conflict(message: str, code: str = "CONFLICT") -> ApiError:
    return ApiError(code, message, 409)
