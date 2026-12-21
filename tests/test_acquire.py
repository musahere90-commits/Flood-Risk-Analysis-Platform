"""Mock HTTPS only. All payloads are tiny synthetic fixtures."""
import json
from unittest.mock import MagicMock

import pytest
import requests

from gis.acquire import acquire, digest, manifest, verify


def response(status=200, body=(), **headers):
    mock = MagicMock()
    mock.__enter__.return_value = mock
    mock.status_code = status
    mock.headers = headers
    mock.iter_content.return_value = iter(body)
    return mock


@pytest.fixture
def job():
    return dict(manifest()["wfp"], limit=10, mode="fetch")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("gis.acquire.time.sleep", lambda _: None)
    session = MagicMock()
    session.head.return_value = response(**{"Content-Length": "2", "ETag": '"one"'})
    session.get.return_value = response(body=[b"{}"])
    return session


@pytest.mark.parametrize("field,bad", [("path", "dem/../x"), ("url", "http://example.org"),
                                       ("limit", -1), ("sha256", "xx"), ("mode", "any")])
def test_manifest(tmp_path, job, field, bad):
    path = tmp_path / "jobs.json"
    job[field] = bad
    path.write_text(json.dumps({"a": job}))
    with pytest.raises(ValueError):
        manifest(path)


def test_fetch_verify_cache_and_refuse_corruption(tmp_path, client, job):
    path = acquire(job, tmp_path, client=client)
    assert digest(path) == "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
    assert acquire(job, tmp_path, client=client) == path
    client.get.assert_called_once()
    path.write_bytes(b"[]")
    with pytest.raises(ValueError, match="SHA-256"):
        acquire(job, tmp_path, client=client)
    assert path.read_bytes() == b"[]"


def test_resume(tmp_path, job, client):
    client.get.side_effect = [response(body=[b"{"]), response(206, [b"}"], **{
        "ETag": '"one"', "Content-Range": "bytes 1-1/2"})]
    assert acquire(job, tmp_path, client=client).read_bytes() == b"{}"
    assert client.get.call_args.kwargs["headers"]["Range"] == "bytes=1-"


def test_retry_and_failure(tmp_path, job, client):
    client.get.side_effect = [requests.Timeout(), response(503), response(404)]
    with pytest.raises(ValueError, match="404"):
        acquire(job, tmp_path, client=client)
    assert not any(p.is_file() for p in tmp_path.rglob("*"))


def test_guardrails(tmp_path, job, client):
    with pytest.raises(PermissionError):
        acquire(manifest()["rivers"], tmp_path, client=client)
    with pytest.raises(ValueError, match="size"):
        acquire(dict(job, limit=1), tmp_path, client=client)
    with pytest.raises(ValueError, match="SHA-256"):
        acquire(dict(job, sha256="0"*64), tmp_path, client=client)
    client.get.return_value = response(body=[b"abc"])
    with pytest.raises(ValueError, match="exceeded"):
        acquire(job, tmp_path, client=client)
    path = tmp_path / job["path"]
    path.write_bytes(b"{}")
    with pytest.raises(FileExistsError):
        acquire(job, tmp_path, client=client)


def test_bad_file(tmp_path):
    path = tmp_path / "x"
    path.write_bytes(b"<html>")
    with pytest.raises(ValueError, match="TIFF"):
        verify(path, manifest()["chirps"])


def test_metadata_and_service_errors(tmp_path, client):
    client.get.return_value = response(body=[b'{"error":{"code":400}}'])
    with pytest.raises(ValueError, match="API error"):
        acquire(manifest()["wfp"], tmp_path, client=client)
    client.head.assert_not_called()


def test_head_retry(tmp_path, client, job):
    client.head.side_effect = [requests.Timeout(), response(503), response(403)]
    with pytest.raises(ValueError, match="HEAD 403"):
        acquire(job, tmp_path, client=client)
    client.get.assert_not_called()


def test_catalog(tmp_path, client):
    client.get.return_value = response(body=[b'{"feed":{"entry":[]}}'])
    with pytest.raises(ValueError, match="no matching"):
        acquire(manifest()["srtm-catalog"], tmp_path, client=client)
    client.get.return_value = response(body=[b'{"feed":{"entry":[{"id":"test"}]}}'])
    assert acquire(manifest()["srtm-catalog"], tmp_path, client=client).exists()


@pytest.mark.parametrize("message,attempts", [("WinError 10013",1), ("timeout",2)])
def test_policy_and_timeouts(tmp_path, client, job, monkeypatch, message, attempts):
    monkeypatch.setenv("FLOOD_CONNECT_TIMEOUT","3")
    monkeypatch.setenv("FLOOD_READ_TIMEOUT","9")
    monkeypatch.setenv("FLOOD_ATTEMPTS","2")
    client.head.side_effect = requests.ConnectionError(message+" private-credential")
    with pytest.raises(requests.ConnectionError) as error:
        acquire(job,tmp_path,client=client)
    assert "private-credential" not in str(error.value)
    assert client.head.call_count == attempts
    assert client.head.call_args.kwargs["timeout"] == (3,9)
    assert not list(tmp_path.rglob("*.part"))


def test_transport_limit_and_http(tmp_path,client,job,monkeypatch):
    with pytest.raises(ValueError,match="HTTPS"):
        acquire(dict(job,url="http://invalid"),tmp_path,client=client)
    monkeypatch.setenv("FLOOD_ATTEMPTS","999")
    with pytest.raises(ValueError,match="attempts"):
        acquire(job,tmp_path,client=client)
    client.head.assert_not_called()
