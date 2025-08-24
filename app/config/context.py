import abc

import aioboto3
from cachetools import TTLCache
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config.config import AppConfig
from app.schemas.files import GetFilesResponse
from app.services.files import FilesService


class AppContext(abc.ABC):

    app_config = AppConfig()

    aiobotocore_session = aioboto3.Session()

    limiter = Limiter(key_func=get_remote_address)

    files_service = FilesService(app_config, aiobotocore_session)

    get_files_cache: TTLCache[str, GetFilesResponse] = TTLCache(
        maxsize=100, ttl=app_config.get_files_cache_ttl
    )
