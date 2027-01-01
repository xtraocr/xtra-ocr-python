import json
import os
import time
import urllib.error
import urllib.request
import uuid

VERSION = "0.1.1"
BASE_URL = "https://xtraocr.com"
SIGNATURES = (b"%PDF-", b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"II*\x00", b"MM\x00*")


class XtraError(Exception):
    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code, self.message = status, code, message


def _request(url, key, data=None, content_type=None, retries=3, timeout=130):
    headers = {"Authorization": "Bearer " + key, "User-Agent": "xtra-ocr-python/" + VERSION}
    if content_type:
        headers["Content-Type"] = content_type
    timed_out = False
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                err = json.load(e)["error"]
                code, message = err.get("code", ""), err.get("message", "")
            except (ValueError, KeyError, TypeError, AttributeError):
                code, message = "http_error", str(e.reason)
            # A read stopped by the time limit took the full 120 seconds: try it once more, not three times.
            give_up = code == "quota_exceeded" or (code == "time_limit_exceeded" and timed_out)
            if e.code not in (429, 503) or give_up or attempt == retries:
                raise XtraError(e.code, code, message) from None
            timed_out = timed_out or code == "time_limit_exceeded"
            try:
                wait = float(e.headers.get("Retry-After", 2))
            except ValueError:
                wait = 2.0
            time.sleep(min(wait, 60))


def _multipart(path, fields):
    with open(path, "rb") as f:
        content = f.read()
    if not content.startswith(SIGNATURES):
        # Never upload a file that is not a document (keys, settings, source code).
        raise XtraError(400, "unsupported_format", "only PDF, PNG, JPEG and TIFF files are read")
    boundary = uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
    filename = os.path.basename(path).replace('"', "_").replace("\r", "_").replace("\n", "_")
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
             "Content-Type: application/octet-stream\r\n\r\n").encode()
    body += content + f"\r\n--{boundary}--\r\n".encode()
    return body, "multipart/form-data; boundary=" + boundary


def parse(path, pages=None, outputs="markdown", api_key=None, base_url=BASE_URL, job_timeout=900, poll=1.0):
    """Read a PDF or an image and return the API result (dict with "markdown" and "pages").

    One call to POST /v1/parse reads up to 1,000 pages, from a file of up to 99 MB, in 120 seconds at most.
    Past that, the API answers 429 time_limit_exceeded and bills nothing. The call is tried once more, then
    XtraError is raised: read fewer pages at a time with pages, such as "1-500" then "501-1000".

    job_timeout and poll are ignored. They are kept so that code written for 0.1.0 still runs.
    """
    key = api_key or os.environ.get("XTRA_KEY")
    if not key:
        raise XtraError(401, "missing_api_key", "set XTRA_KEY (create a key at https://xtraocr.com/signup)")
    fields = {"outputs": outputs}
    if pages:
        fields["pages"] = pages
    body, content_type = _multipart(path, fields)
    return _request(base_url + "/v1/parse", key, body, content_type)
