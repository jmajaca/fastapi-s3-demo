from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config.context import AppContext
from app.config.logger import setup_logger
from app.middleware.correlation import CorrelationMiddleware
from app.middleware.metrics import MetricsMiddleware
from app.routers import files, health

app = FastAPI(
    title="FastAPI S3 application",
    description="Manage files in S3 with REST endpoints",
    version=AppContext.app_config.version,
)

instrumentator = Instrumentator().instrument(app)


@app.on_event("startup")
async def startup_logger() -> None:
    config = AppContext.app_config
    setup_logger(
        config.log_level,
        config.log_colorize,
        config.log_serialize,
        no_log_endpoints={"/health", "/metrics"},
    )


@app.on_event("startup")
async def statrup_prometheus() -> None:
    instrumentator.expose(app)


app.include_router(files.router, prefix="/v1")
app.include_router(health.router)

app.add_middleware(MetricsMiddleware)
app.add_middleware(CorrelationMiddleware)

app.state.limiter = AppContext.limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error", "error": str(exc)},
    )
