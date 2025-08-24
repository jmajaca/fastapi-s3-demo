import datetime

from pydantic import BaseModel


class GetFilesResponse(BaseModel):
    files: list["GetFilesResponseElement"]
    is_truncated: bool
    next_marker: str | None


class GetFilesResponseElement(BaseModel):
    file_name: str
    size: int
    last_modified: datetime.datetime
    file_type: str


class GetDownloadLinkResponse(BaseModel):
    download_url: str
    expires_at: datetime.datetime
