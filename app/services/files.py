import io
from datetime import datetime
from urllib.parse import parse_qs, quote, unquote, urlparse

from aioboto3.session import Session
from boto3.s3.transfer import TransferConfig
from fastapi import HTTPException, UploadFile
from loguru import logger

from app.config.config import AppConfig
from app.config.prometheus import FILE_UPLOAD_SIZE
from app.schemas.files import (
    GetDownloadLinkResponse,
    GetFilesResponse,
    GetFilesResponseElement,
)


class FilesService:

    def __init__(self, config: AppConfig, boto_session: Session) -> None:
        self._config = config
        self._boto_session = boto_session

    async def get_files(
        self, prefix: str, recursive: bool, max_keys: int, marker: str | None = None
    ) -> GetFilesResponse:
        prefix = unquote(prefix)
        if not prefix.endswith("/"):
            prefix += "/"

        params = {
            "Bucket": self._config.s3_bucket_name,
            "Prefix": prefix,
            "MaxKeys": max_keys,
        }
        if marker:
            params["ContinuationToken"] = unquote(marker)
        if not recursive:
            params["Delimiter"] = "/"

        async with self._boto_session.client("s3") as client:
            response = await client.list_objects_v2(**params)

        if "Contents" not in response:
            logger.info(f"No files found for prefix {prefix}")
            raise HTTPException(status_code=404, detail="No files found")

        files: list[GetFilesResponseElement] = []

        for content in response["Contents"]:
            if content["Key"].endswith("/"):
                logger.info(content["Key"])
                continue
            files.append(
                GetFilesResponseElement(
                    file_name=content["Key"],
                    size=content["Size"],
                    last_modified=content["LastModified"],
                    file_type=self._get_file_type(content["Key"]),
                )
            )

        logger.info(
            f"List files: prefix={prefix}, recursive={recursive}, count={len(files)}"
        )

        next_continuation_token = response.get("NextContinuationToken", None)

        return GetFilesResponse(
            files=files,
            is_truncated=response["IsTruncated"],
            next_marker=(
                quote(next_continuation_token) if next_continuation_token else None
            ),
        )

    async def upload_file(self, prefix: str, file: UploadFile) -> None:
        if file.filename is None:
            logger.info("Filename is empty")
            raise HTTPException(status_code=400, detail="Invalid file name")
        file_type = self._get_file_type(file.filename)
        # this could also be part of validator
        if file_type not in self._config.allowed_file_types:
            logger.info(f"File type {file_type} of file {file.filename} is not valid")
            raise HTTPException(status_code=400, detail="Invalid file type")
        contents = await file.read()
        key = self._get_full_file_path(prefix, file.filename)
        config = TransferConfig(multipart_threshold=100 * 1024 * 1024)  # 100MB
        async with self._boto_session.client("s3") as client:
            await client.upload_fileobj(
                Bucket=self._config.s3_bucket_name,
                Key=key,
                Fileobj=io.BytesIO(contents),
                Config=config,
            )
        FILE_UPLOAD_SIZE.observe(len(contents))
        logger.info(f"Uploaded file: {key}, size={len(contents)} bytes")

    async def delete_file(self, prefix: str, filename: str) -> None:
        key = self._get_full_file_path(prefix, filename)
        async with self._boto_session.client("s3") as client:
            await client.delete_object(
                Bucket=self._config.s3_bucket_name,
                Key=key,
            )
        logger.info(f"Deleted file: {key}")

    async def get_download_link(
        self, prefix: str, filename: str
    ) -> GetDownloadLinkResponse:
        key = self._get_full_file_path(prefix, filename)
        async with self._boto_session.client("s3") as client:
            url = await client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": self._config.s3_bucket_name,
                    "Key": key,
                },
                ExpiresIn=self._config.download_link_expiry_seconds,
            )
        expires_at = datetime.fromtimestamp(
            float(str(parse_qs(urlparse(url).query)["Expires"][0]))
        )
        logger.info(
            f"Generated download link for {key} expiring in {self._config.download_link_expiry_seconds}s"
        )
        return GetDownloadLinkResponse(download_url=url, expires_at=expires_at)

    def _get_file_type(self, file_name: str) -> str:
        if "." in file_name:
            return file_name.rsplit(".", 1)[-1]
        return "unknown"

    def _get_full_file_path(self, prefix: str, filename: str) -> str:
        return f"{unquote(prefix).rstrip('/')}/{unquote(filename)}"
