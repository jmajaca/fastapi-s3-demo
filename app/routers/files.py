from fastapi import APIRouter, File, Path, Query, Request, UploadFile, status

from app.config.context import AppContext
from app.schemas.files import GetDownloadLinkResponse, GetFilesResponse

router = APIRouter(prefix="/files")

files_service = AppContext.files_service
get_files_cache = AppContext.get_files_cache
limiter = AppContext.limiter


@router.get("/{prefix}", summary="Get files from S3")
@limiter.limit("10/minute")
async def get_files(
    request: Request,
    prefix: str = Path(..., description="S3 prefix (directory)"),
    recursive: bool = Query(..., description="Include files from subdirectories"),
    max_keys: int = Query(
        ..., ge=1, le=1000, description="Maximum number of files to return"
    ),
    marker: str | None = Query(
        None,
        description="Token for continuing listing files if last response was truncated",
    ),
) -> GetFilesResponse:
    cache_key = f"{prefix}:{recursive}:{max_keys}:{marker}"
    if cache_key in get_files_cache:
        return get_files_cache[cache_key]
    response = await files_service.get_files(prefix, recursive, max_keys, marker)
    get_files_cache[cache_key] = response
    return response


@router.post(
    "/{prefix}", status_code=status.HTTP_201_CREATED, summary="Upload file to S3"
)
@limiter.limit("5/minute")
async def upload_file(
    request: Request,
    prefix: str = Path(..., description="S3 prefix (directory)"),
    file: UploadFile = File(..., description="The file to upload"),
) -> None:
    await files_service.upload_file(prefix, file)
    for cache_key in [
        key for key in get_files_cache.keys() if key.startswith(f"{prefix}:")
    ]:
        del get_files_cache[cache_key]


@router.delete(
    "/{prefix}/{filename}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete file from S3",
)
@limiter.limit("3/minute")
async def delete_file(
    request: Request,
    prefix: str = Path(..., description="S3 prefix (directory)"),
    filename: str = Path(..., description="Name of the file"),
) -> None:
    await files_service.delete_file(prefix, filename)
    for cache_key in [
        key for key in get_files_cache.keys() if key.startswith(f"{prefix}:")
    ]:
        del get_files_cache[cache_key]


@router.get("/{prefix}/{filename}/download", summary="Get S3 download link")
@limiter.limit("10/minute")
async def get_download_link(
    request: Request,
    prefix: str = Path(..., description="S3 prefix (directory)"),
    filename: str = Path(..., description="Name of the file"),
) -> GetDownloadLinkResponse:
    return await files_service.get_download_link(prefix, filename)
