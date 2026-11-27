"""The local viewer must support actual HTTP range requests for media seeking."""

from __future__ import annotations

import threading
from contextlib import closing
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import pytest

from mathmark.serve import MediaRequestHandler


@pytest.fixture
def server(tmp_path):
    (tmp_path / "recording.wav").write_bytes(b"0123456789")
    handler = partial(MediaRequestHandler, directory=str(tmp_path))
    instance = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=instance.serve_forever, daemon=True)
    thread.start()
    yield instance.server_port
    instance.shutdown()
    instance.server_close()
    thread.join()


@pytest.mark.parametrize(
    "requested,status,content,header",
    [
        ("bytes=2-5", 206, b"2345", "bytes 2-5/10"),
        ("bytes=7-", 206, b"789", "bytes 7-9/10"),
        ("bytes=-3", 206, b"789", "bytes 7-9/10"),
        ("bytes=2-99", 206, b"23456789", "bytes 2-9/10"),
        ("bytes=20-", 416, b"", "bytes */10"),
        ("bytes=5-2", 416, b"", "bytes */10"),
        ("bytes=-0", 416, b"", "bytes */10"),
        ("bytes=bad", 416, b"", "bytes */10"),
    ],
)
def test_range_responses(server, requested, status, content, header):
    with closing(HTTPConnection("127.0.0.1", server, timeout=5)) as client:
        client.request("GET", "/recording.wav", headers={"Range": requested})
        response = client.getresponse()
        assert response.status == status
        assert response.getheader("Content-Range") == header
        assert response.getheader("Accept-Ranges") == "bytes"
        assert response.read() == content


def test_normal_and_head_requests(server):
    with closing(HTTPConnection("127.0.0.1", server, timeout=5)) as client:
        client.request("GET", "/recording.wav")
        response = client.getresponse()
        assert response.status == 200 and response.read() == b"0123456789"
        client.request("HEAD", "/recording.wav", headers={"Range": "bytes=2-5"})
        response = client.getresponse()
        assert response.status == 206 and response.getheader("Content-Length") == "4"
        assert response.read() == b""
