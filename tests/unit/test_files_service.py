from typing import cast
from unittest.mock import ANY, AsyncMock, MagicMock

import pytest
from aioboto3.session import Session
from fastapi import HTTPException, UploadFile
from pytest_mock import MockerFixture

from app.config.config import AppConfig
from app.services.files import FilesService


class DummyUploadFile:

    def __init__(self, filename: str) -> None:
        self.filename = filename

    async def read(self) -> bytes:
        return b"file content"


@pytest.fixture
def config_mock() -> AppConfig:
    config = MagicMock(spec=AppConfig)
    config.s3_bucket_name = "test-bucket"
    config.allowed_file_types = {"txt", "csv"}
    config.download_link_expiry_seconds = 3600
    return config


@pytest.fixture
def boto_session_mock() -> Session:
    return MagicMock(spec=Session)


@pytest.fixture
def service(config_mock: AppConfig, boto_session_mock: Session) -> FilesService:
    return FilesService(config=config_mock, boto_session=boto_session_mock)


@pytest.mark.asyncio
async def test_get_files_empty(service: FilesService, mocker: MockerFixture) -> None:
    client_mock: AsyncMock = AsyncMock()
    mocker.patch.object(client_mock, "list_objects_v2", return_value={})
    mocker.patch.object(service._boto_session, "client", return_value=client_mock)

    with pytest.raises(HTTPException) as exc_info:
        await service.get_files("test/", recursive=False, max_keys=10)
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_upload_file_success(
    service: FilesService, mocker: MockerFixture
) -> None:
    file = DummyUploadFile("example.txt")
    s3_client = AsyncMock()
    context_manager = AsyncMock()
    context_manager.__aenter__.return_value = s3_client
    context_manager.__aexit__.return_value = None

    upload_fileobj_mock = mocker.patch.object(
        s3_client, "upload_fileobj", return_value={}
    )
    mocker.patch.object(service._boto_session, "client", return_value=context_manager)

    await service.upload_file("mydir", cast(UploadFile, file))

    upload_fileobj_mock.assert_called_once_with(
        Bucket="test-bucket",
        Key="mydir/example.txt",
        Fileobj=ANY,
        Config=ANY,
    )


@pytest.mark.asyncio
async def test_upload_file_not_allowed_type(
    service: FilesService, mocker: MockerFixture
) -> None:
    file = DummyUploadFile("example.md")
    s3_client = AsyncMock()
    context_manager = AsyncMock()
    context_manager.__aenter__.return_value = s3_client
    context_manager.__aexit__.return_value = None

    put_object_mock = mocker.patch.object(s3_client, "put_object", return_value={})
    mocker.patch.object(service._boto_session, "client", return_value=context_manager)

    with pytest.raises(HTTPException) as exc_info:
        await service.upload_file("mydir", cast(UploadFile, file))
    assert exc_info.value.status_code == 400

    put_object_mock.assert_not_called()
