"""Unit tests for pn.fetch (async HTTP client)."""

from __future__ import annotations

import asyncio
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Generator, Mapping, Optional
from urllib.parse import urlsplit

import pytest

from pythonnative.net import HTTPError, Response, _build_request, fetch

# ======================================================================
# Mini HTTP server fixture
# ======================================================================


class _EchoHandler(BaseHTTPRequestHandler):
    """Records every request and replies with metadata or canned content.

    Routes:
      - ``GET /text`` → ``"hello"`` with ``Content-Type: text/plain``.
      - ``GET /json`` → ``{"ok": True}``.
      - ``GET /status/<code>`` → empty body with that status code.
      - ``POST /echo`` → JSON object echoing method, path, body, headers.
    """

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        # Suppress per-request stderr noise.
        return

    def do_GET(self) -> None:
        if self.path == "/text":
            body = b"hello"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/json":
            body = json.dumps({"ok": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.startswith("/status/"):
            code = int(self.path.rsplit("/", 1)[-1])
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:
        path_only = self.path.split("?", 1)[0]
        if path_only != "/echo":
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b""
        payload = {
            "method": self.command,
            "path": self.path,
            "body": raw.decode("utf-8"),
            "headers": {k: v for k, v in self.headers.items()},
        }
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture(scope="module")
def echo_server() -> Generator[str, None, None]:
    server = HTTPServer(("127.0.0.1", 0), _EchoHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=2.0)


# ======================================================================
# Tests
# ======================================================================


def test_get_text(echo_server: str) -> None:
    async def run() -> Response:
        return await fetch(echo_server + "/text")

    resp = asyncio.run(run())
    assert resp.status == 200
    assert resp.ok
    assert resp.text() == "hello"


def test_get_json(echo_server: str) -> None:
    async def run() -> Response:
        return await fetch(echo_server + "/json")

    resp = asyncio.run(run())
    assert resp.json() == {"ok": True}


def test_repr_summarizes_body(echo_server: str) -> None:
    async def run() -> Response:
        return await fetch(echo_server + "/text")

    resp = asyncio.run(run())
    text = repr(resp)
    assert "status=200" in text
    assert f"{len(resp.content)} bytes" in text
    assert resp.text() not in text


def test_non_2xx_does_not_raise_but_keeps_body(echo_server: str) -> None:
    async def run() -> Response:
        return await fetch(echo_server + "/status/418")

    resp = asyncio.run(run())
    assert resp.status == 418
    assert resp.ok is False


def test_raise_for_status_on_4xx(echo_server: str) -> None:
    async def run() -> None:
        resp = await fetch(echo_server + "/status/404")
        resp.raise_for_status()

    with pytest.raises(HTTPError) as exc_info:
        asyncio.run(run())
    assert exc_info.value.status == 404


def test_post_dict_body_becomes_json(echo_server: str) -> None:
    async def run() -> dict:
        resp = await fetch(
            echo_server + "/echo",
            method="POST",
            body={"name": "Alice"},
        )
        return resp.json()

    body = asyncio.run(run())
    assert body["method"] == "POST"
    assert body["headers"].get("Content-Type") == "application/json"
    assert json.loads(body["body"]) == {"name": "Alice"}


def test_post_string_body(echo_server: str) -> None:
    async def run() -> dict:
        resp = await fetch(echo_server + "/echo", method="POST", body="raw")
        return resp.json()

    assert asyncio.run(run())["body"] == "raw"


def test_query_params_are_appended(echo_server: str) -> None:
    async def run() -> Response:
        return await fetch(
            echo_server + "/echo",
            method="POST",
            params={"q": "hi there", "limit": 5},
        )

    resp = asyncio.run(run())
    body = resp.json()
    # urlencode preserves order for sorted dicts; check both keys are present.
    assert "q=hi+there" in body["path"]
    assert "limit=5" in body["path"]


def test_unreachable_host_raises_oserror() -> None:
    # Bind to an ephemeral port then close it, guaranteeing nothing listens.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    async def run() -> Response:
        return await fetch(f"http://127.0.0.1:{port}/", timeout=2.0)

    with pytest.raises(OSError):
        asyncio.run(run())


@pytest.mark.parametrize(
    "header_name",
    ["Content-Type", "content-type", "CONTENT-TYPE", "Content-type"],
)
def test_custom_content_type_is_preserved_regardless_of_casing(header_name: str) -> None:
    original_headers = {header_name: "application/merge-patch+json"}
    request = _build_request(
        url="https://example.com/users",
        method="POST",
        headers=original_headers,
        body={"name": "Ada"},
        params=None,
    )
    content_types = [value for name, value in request.header_items() if name.lower() == "content-type"]
    assert content_types == ["application/merge-patch+json"]
    assert original_headers == {header_name: "application/merge-patch+json"}
    assert isinstance(request.data, bytes)
    assert json.loads(request.data.decode("utf-8")) == {"name": "Ada"}


def test_mapping_body_defaults_to_application_json() -> None:
    request = _build_request(
        url="https://example.com/users",
        method="POST",
        headers=None,
        body={"name": "Ada"},
        params=None,
    )
    content_types = [value for name, value in request.header_items() if name.lower() == "content-type"]
    assert content_types == ["application/json"]
    assert isinstance(request.data, bytes)
    assert json.loads(request.data.decode("utf-8")) == {"name": "Ada"}


@pytest.mark.parametrize(
    ("url", "selector", "fragment"),
    [
        pytest.param("https://example.test/items", "/items?q=hello+world", "", id="plain"),
        pytest.param("https://example.test/items?existing=1", "/items?existing=1&q=hello+world", "", id="query"),
        pytest.param("https://example.test/items#details", "/items?q=hello+world", "details", id="fragment"),
        pytest.param(
            "https://example.test/items?existing=1#details",
            "/items?existing=1&q=hello+world",
            "details",
            id="query-and-fragment",
        ),
        pytest.param(
            "https://example.test/#/route?tab=1", "/?q=hello+world", "/route?tab=1", id="question-in-fragment"
        ),
    ],
)
def test_params_are_added_before_the_fragment(url: str, selector: str, fragment: str) -> None:
    request = _build_request(url=url, method="GET", headers=None, body=None, params={"q": "hello world"})
    assert request.selector == selector
    assert urlsplit(request.full_url).fragment == fragment


def test_params_keep_the_existing_query_verbatim() -> None:
    existing = "tag=a&tag=b&name=J%C3%BCrgen%20K&blank="
    request = _build_request(
        url=f"https://example.test/items?{existing}#details", method="GET", headers=None, body=None, params={"q": 1}
    )
    assert request.selector == f"/items?{existing}&q=1"
    assert urlsplit(request.full_url).fragment == "details"


def test_list_params_become_repeated_parameters() -> None:
    request = _build_request(
        url="https://example.test/items?tag=a#details",
        method="GET",
        headers=None,
        body=None,
        params={"tag": ["b", "c"], "limit": 5},
    )
    assert request.selector == "/items?tag=a&tag=b&tag=c&limit=5"
    assert urlsplit(request.full_url).fragment == "details"


@pytest.mark.parametrize("params", [None, {}, {"tag": []}], ids=["absent", "empty", "empty-list"])
@pytest.mark.parametrize("url", ["https://example.test/items", "https://example.test/items?existing=1#details"])
def test_empty_params_leave_the_url_unchanged(url: str, params: Optional[Mapping[str, Any]]) -> None:
    request = _build_request(url=url, method="GET", headers=None, body=None, params=params)
    assert request.full_url == url


# ======================================================================
# Multipart uploads, progress, and streaming
# ======================================================================


class _EchoBodyHandler(BaseHTTPRequestHandler):
    """Report what arrived, so tests can check the encoded request."""

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        reply = json.dumps(
            {
                "content_type": self.headers.get("Content-Type"),
                "length": length,
                "chunked": self.headers.get("Transfer-Encoding"),
                "body": body.decode("latin-1"),
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Length", "200000")
        self.end_headers()
        self.wfile.write(b"z" * 200000)

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture
def upload_url() -> Generator[str, None, None]:
    server = HTTPServer(("127.0.0.1", 0), _EchoBodyHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


async def test_files_are_sent_as_multipart(upload_url: str, tmp_path: Path) -> None:
    photo = tmp_path / "trail.png"
    photo.write_bytes(b"\x89PNG")
    response = await fetch(
        upload_url,
        method="POST",
        body={"caption": "Trailhead"},
        files={"photo": photo, "note": ("note.txt", b"hello", "text/plain"), "raw": b"\x00"},
    )
    reply = response.json()
    assert reply["content_type"].startswith("multipart/form-data; boundary=")
    body = reply["body"]
    assert 'name="caption"\r\n\r\nTrailhead' in body
    assert 'name="photo"; filename="trail.png"\r\nContent-Type: image/png\r\n\r\n\x89PNG' in body
    assert 'name="note"; filename="note.txt"\r\nContent-Type: text/plain\r\n\r\nhello' in body
    assert 'name="raw"; filename="raw"\r\nContent-Type: application/octet-stream' in body


def test_files_refuse_a_non_mapping_body() -> None:
    with pytest.raises(TypeError, match="form fields"):
        _build_request(url="http://x", method="POST", headers=None, body="text", params=None, files={"a": b"1"})


async def test_upload_progress_reports_on_the_loop_with_a_declared_length(upload_url: str) -> None:
    seen: list[tuple[int, int]] = []
    payload = b"a" * (200 * 1024)
    response = await fetch(
        upload_url, method="POST", body=payload, on_upload_progress=lambda sent, total: seen.append((sent, total))
    )
    await asyncio.sleep(0)
    reply = response.json()
    assert reply["length"] == len(payload) and reply["chunked"] is None
    assert seen[-1] == (len(payload), len(payload))
    assert [sent for sent, _ in seen] == sorted(sent for sent, _ in seen)
    assert len(seen) >= 3


async def test_streamed_responses_arrive_in_chunks(upload_url: str) -> None:
    response = await fetch(upload_url, stream=True)
    assert response.status == 200 and response.content == b""
    chunks = [chunk async for chunk in response.chunks(50000)]
    assert sum(len(chunk) for chunk in chunks) == 200000 and len(chunks) >= 4
    with pytest.raises(RuntimeError, match="stream=True"):
        async for _ in response.chunks():
            pass


async def test_streamed_read_and_close(upload_url: str) -> None:
    response = await fetch(upload_url, stream=True)
    assert len(await response.read()) == 200000
    assert len(response.content) == 200000
    abandoned = await fetch(upload_url, stream=True)
    await abandoned.close()
    await abandoned.close()
