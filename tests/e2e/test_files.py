import pytest
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def setup_env_and_context(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("S3_BUCKET_NAME", "jmajaca-fastapi-staging-bucket")
    monkeypatch.setenv("ALLOWED_FILE_TYPES", '["txt"]')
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
async def test_files_operations(fastapi_client: TestClient) -> None:
    prefix = "e2e-test"
    filename = "example.txt"
    base_url = "/v1/files"

    response = fastapi_client.post(
        f"{base_url}/{prefix}",
        files={"file": (filename, b"file content", "text/plain")},
    )

    assert response.status_code == 201

    response = fastapi_client.get(
        f"{base_url}/{prefix}", params={"max_keys": "2", "recursive": "true"}
    )

    file = response.json()["files"][0]

    assert file["file_name"] == f"{prefix}/{filename}"
    assert file["file_type"] == "txt"

    response = fastapi_client.delete(f"{base_url}/{prefix}/{filename}")

    assert response.status_code == 204

    response = fastapi_client.get(
        f"{base_url}/{prefix}", params={"max_keys": "2", "recursive": "true"}
    )

    assert response.status_code == 404
