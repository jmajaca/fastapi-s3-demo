import logging
import sys
from enum import Enum
from typing import Mapping

from loguru import logger

from app.config.context_vars import correlation_id_context


class LogLevel(str, Enum):
    NOTSET = "NOTSET"
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class InterceptHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno  # type: ignore

        # Find caller from where originated the log message
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back  # type: ignore
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


# https://github.com/encode/starlette/issues/864
class NoLogEndpointFilter(logging.Filter):
    def __init__(self, no_log_endpoints: set[str]) -> None:
        super().__init__("no_log_endpoint_filter")
        self.no_log = no_log_endpoints

    def filter(self, record: logging.LogRecord) -> bool:
        if record.args is None or isinstance(record.args, Mapping):
            return False
        else:
            return record.args[2] not in self.no_log


def setup_logger(
    level: LogLevel = LogLevel.INFO,
    colorize: bool = True,
    serialize: bool = False,
    no_log_endpoints: set[str] = set(),
) -> None:
    logger.configure(
        patcher=lambda record: record["extra"].update(
            correlation_id=correlation_id_context.get(),
        )
    )

    logger.remove()

    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<red>{extra[correlation_id]}</red> | "
        "<cyan>{file}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>",
        level=level.value,
        backtrace=False,
        diagnose=False,
        colorize=colorize,
        serialize=serialize,
    )

    logging.root.handlers = []
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)

    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers = [InterceptHandler()]
        uvicorn_logger.propagate = False

    logging.getLogger("uvicorn.access").addFilter(NoLogEndpointFilter(no_log_endpoints))
