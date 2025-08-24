from pydantic_settings import BaseSettings

from app.config.logger import LogLevel


class AppConfig(BaseSettings, case_sensitive=False):

    s3_bucket_name: str
    allowed_file_types: list[str]
    download_link_expiry_seconds: int = 3600
    version: str
    log_level: LogLevel
    log_colorize: bool
    log_serialize: bool
    get_files_cache_ttl: int = 300
