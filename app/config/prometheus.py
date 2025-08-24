from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    "api_requests_total",
    "Total API requests by method and endpoint",
    ["method", "endpoint"],
)

REQUEST_ERRORS = Counter(
    "api_request_errors_total",
    "Total API errors by status code and endpoint",
    ["status_code", "endpoint"],
)

FILE_UPLOAD_SIZE = Histogram(
    "file_upload_size_bytes", "Size of uploaded files in bytes"
)

FILES_LISTED_BY_TYPE = Counter(
    "files_listed_by_type_total",
    "Total number of files returned in get responses, grouped by file type",
    ["file_type"],
)
