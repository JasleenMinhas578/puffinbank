"""Errors the service layer raises, and how they become HTTP responses.

Services know nothing about HTTP. They raise one of these, and the handler
registered in main.py turns it into a status code and a small JSON body.
"""
from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 400
    code = "invalid_request"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class InvalidRequest(AppError):
    status_code = 400
    code = "invalid_request"


class InsufficientFunds(AppError):
    status_code = 400
    code = "insufficient_funds"


class NotAuthenticated(AppError):
    status_code = 401
    code = "not_authenticated"


class Forbidden(AppError):
    status_code = 403
    code = "forbidden"


class NotFound(AppError):
    status_code = 404
    code = "not_found"


class TooManyRequests(AppError):
    status_code = 429
    code = "too_many_requests"


class Conflict(AppError):
    status_code = 409
    code = "conflict"


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )
