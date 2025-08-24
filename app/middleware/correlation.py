import uuid
from typing import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config.context_vars import correlation_id_context


class CorrelationMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:

        corr_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4())[:8])
        correlation_id_context.set(corr_id)

        response: Response = await call_next(request)

        response.headers["X-Correlation-ID"] = corr_id

        return response
