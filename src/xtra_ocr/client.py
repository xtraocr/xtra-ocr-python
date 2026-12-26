import json
import os
import time
import urllib.error
import urllib.request
import uuid

BASE_URL = "https://xtraocr.com"
SIGNATURES = (b"%PDF-", b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"II*\x00", b"MM\x00*")


class XtraError(Exception):
    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code, self.message = status, code, message


def _request(url, key, data=None, content_type=None, retries=3, timeout=130):
    headers = {"Authorization": "Bearer " + key, "User-Agent": "xtra-ocr-python/0.1.0"}
    if content_type:
        headers["Content-Type"] = content_type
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
            if e.code not in (429, 503) or code == "quota_exceeded" or attempt == retries:
                raise XtraError(e.code, code, message) from None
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

    Short documents use POST /v1/parse; documents too long for it go through /v1/jobs.
    """
    key = api_key or os.environ.get("XTRA_KEY")
    if not key:
        raise XtraError(401, "missing_api_key", "set XTRA_KEY (create a key at https://xtraocr.com/signup)")
    fields = {"outputs": outputs}
    if pages:
        fields["pages"] = pages
    body, content_type = _multipart(path, fields)
    try:
        return _request(base_url + "/v1/parse", key, body, content_type)
    except XtraError as e:
        if e.code != "too_long_for_sync":
            raise
    job = _request(base_url + "/v1/jobs", key, body, content_type)
    url = f"{base_url}/v1/jobs/{job['id']}"
    end = time.monotonic() + job_timeout
    while time.monotonic() < end:
        state = _request(url, key)
        if state["status"] == "succeeded":
            return _request(url + "/result", key)
        if state["status"] in ("failed", "canceled"):
            err = state.get("error") or {}
            raise XtraError(200, err.get("code", state["status"]), err.get("message", "the job did not finish"))
        time.sleep(poll)
    raise XtraError(408, "job_timeout", f"job {job['id']} is still running")
