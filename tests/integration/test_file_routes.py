from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from app.services.files import FilesService


@pytest.fixture(autouse=True)
def setup_env_and_context(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("S3_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("ALLOWED_FILE_TYPES", '["txt","jpg","png"]')
    monkeypatch.setenv("DOWNLOAD_LINK_EXPIRY_SECONDS", "3600")
    monkeypatch.setenv("VERSION", "1.0.0")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv("LOG_COLORIZE", "true")
    monkeypatch.setenv("LOG_SERIALIZE", "false")


@pytest.fixture
def fastapi_client() -> TestClient:
    from app.main import app

    return TestClient(app)


@pytest.mark.asyncio
async def test_upload_file_success(
    fastapi_client: TestClient, mocker: MockerFixture
) -> None:
    mock_upload = mocker.patch.object(
        FilesService, "upload_file", return_value=AsyncMock()
    )

    response = fastapi_client.post(
        "/v1/files/test", files={"file": ("example.txt", b"file content", "text/plain")}
    )

    assert response.status_code == 201
    mock_upload.assert_called_once()
