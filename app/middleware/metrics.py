from typing import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config.prometheus import REQUEST_COUNT, REQUEST_ERRORS


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        endpoint = request.url.path
        method = request.method

        REQUEST_COUNT.labels(method=method, endpoint=endpoint).inc()

        response: Response = await call_next(request)

        if response.status_code >= 400:
            REQUEST_ERRORS.labels(
                status_code=str(response.status_code), endpoint=endpoint
            ).inc()

        return response
