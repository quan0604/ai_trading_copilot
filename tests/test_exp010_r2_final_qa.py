"""Independent EXP-010-R2 probes. All archives and HTTP responses are synthetic."""

import hashlib
import http.client
import io
import json
import os
import subprocess
import urllib.request
import zipfile
from dataclasses import asdict
from decimal import Decimal
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.response import addinfourl

import pytest

from src.exploratory.histdata import adapter as hd

MONTH = "2024-01"
URL = "https://www.histdata.com/start"
REFS = ("R1-EXP-001", "protocol:v1.1")
ROW = b"20240101 000000001,1,2,0\n"


def make_archive(path, rows=ROW, status=b"synthetic status"):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("DAT_ASCII_XAUUSD_T_202401.csv", rows)
        archive.writestr("status.txt", status)
    return path.read_bytes()


class Response:
    status = 200

    def __init__(self, data, url=URL, length=None, fail_after=None):
        self.data = io.BytesIO(data)
        self.url = url
        self.fail_after = fail_after
        self.closed = False
        self.headers = {"Content-Type": "application/zip"}
        if length is not None:
            self.headers["Content-Length"] = str(length)

    def geturl(self):
        return self.url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self.closed = True

    def read(self, size):
        if self.fail_after is not None and self.data.tell() >= self.fail_after:
            raise OSError("synthetic interrupted transfer")
        return self.data.read(min(size, self.fail_after or size))


def download(root, response):
    with patch.object(hd, "_open_histdata", return_value=(response, (URL,))):
        return hd.download_archive(URL, root / "out.zip", external_storage_root=root,
                                   expected_source_month=MONTH, authority_refs=REFS)


def test_corrupt_crc_is_rejected(tmp_path):
    path = tmp_path / "corrupt.zip"
    data = make_archive(path)
    assert ROW in data
    path.write_bytes(data.replace(ROW, ROW.replace(b",1,2,", b",1,3,"), 1))
    with pytest.raises(hd.HistDataError, match="CRC"):
        hd.parse_archive(path, expected_source_month=MONTH)


def test_interrupted_download_leaves_no_output(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    response = Response(data, fail_after=8)
    with pytest.raises(OSError, match="interrupted"):
        download(tmp_path, response)
    assert response.closed
    assert not (tmp_path / "out.zip").exists()
    assert list(tmp_path.glob(".histdata-*")) == []


def test_truncated_length_delimited_http_body_is_rejected(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    wire = (b"HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nContent-Length: "
            + str(len(data)).encode() + b"\r\n\r\n" + data[:-5])
    class Socket:
        def makefile(self, *args, **kwargs): return io.BytesIO(wire)
    raw = http.client.HTTPResponse(Socket())
    raw.begin()
    class WrappedResponse:
        status = raw.status
        headers = raw.headers
        def geturl(self): return URL
        def read(self, size): return raw.read(size)
        def __enter__(self): return self
        def __exit__(self, *args): raw.close()
    with pytest.raises(hd.HistDataError, match="(truncated|Content-Length)"):
        download(tmp_path, WrappedResponse())
    assert not (tmp_path / "out.zip").exists()
    assert list(tmp_path.glob(".histdata-*")) == []


def test_chunked_http_response_is_decoded_and_verified(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    chunk = f"{len(data):X}\r\n".encode() + data + b"\r\n0\r\n\r\n"
    wire = b"HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nTransfer-Encoding: chunked\r\n\r\n" + chunk
    class Socket:
        def makefile(self, *args, **kwargs): return io.BytesIO(wire)
    raw = http.client.HTTPResponse(Socket())
    raw.begin()
    class WrappedResponse:
        status = raw.status
        headers = raw.headers
        def geturl(self): return URL
        def read(self, size): return raw.read(size)
        def __enter__(self): return self
        def __exit__(self, *args): raw.close()
    record = download(tmp_path, WrappedResponse())
    assert record["byte_count"] == len(data)
    assert (tmp_path / "out.zip").read_bytes() == data


def test_truncated_chunked_response_is_rejected_and_cleaned(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    chunk = f"{len(data):X}\r\n".encode() + data + b"\r\n"  # Missing final zero chunk.
    wire = b"HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nTransfer-Encoding: chunked\r\n\r\n" + chunk
    class Socket:
        def makefile(self, *args, **kwargs): return io.BytesIO(wire)
    raw = http.client.HTTPResponse(Socket())
    raw.begin()
    class WrappedResponse:
        status = raw.status
        headers = raw.headers
        def geturl(self): return URL
        def read(self, size): return raw.read(size)
        def __enter__(self): return self
        def __exit__(self, *args): raw.close()
    with pytest.raises((hd.HistDataError, http.client.IncompleteRead)):
        download(tmp_path, WrappedResponse())
    assert not (tmp_path / "out.zip").exists()
    assert list(tmp_path.glob(".histdata-*")) == []


def test_advertised_http_length_mismatch_is_rejected(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    # Exercise the standard library's bounded HTTPResponse.read(size) behavior.
    wire = (b"HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nContent-Length: "
            + str(len(data) + 100).encode() + b"\r\n\r\n" + data)
    class Socket:
        def makefile(self, *args, **kwargs):
            return io.BytesIO(wire)
    http_response = http.client.HTTPResponse(Socket())
    http_response.begin()
    class HTTPResponseWrapper:
        status = http_response.status
        headers = http_response.headers
        def geturl(self): return URL
        def read(self, size): return http_response.read(size)
        def __enter__(self): return self
        def __exit__(self, *args): http_response.close()
    response = HTTPResponseWrapper()
    with pytest.raises(hd.HistDataError):
        download(tmp_path, response)
    assert not (tmp_path / "out.zip").exists()


def test_archive_replacement_cannot_diverge_from_metadata(tmp_path):
    path = tmp_path / "source.zip"
    make_archive(path)
    ticks, meta = hd.parse_archive(path, expected_source_month=MONTH)
    make_archive(path, ROW.replace(b",1,2,", b",3,4,"))
    replacement_hash = hashlib.sha256(ROW.replace(b",1,2,", b",3,4,")).hexdigest()
    assert meta["csv_sha256"] != replacement_hash
    try:
        rows = list(ticks)
    except hd.HistDataError:
        return  # Rejecting a changed archive is also valid.
    assert [row.bid for row in rows] == [Decimal("1")]


def test_manifest_cannot_bind_rows_from_a_temporarily_replaced_archive(tmp_path):
    original = make_archive(tmp_path / "source.zip")
    record = download(tmp_path, Response(original))
    target = tmp_path / "out.zip"
    replacement = make_archive(tmp_path / "replacement.zip", ROW + b"20240101 000000002,3,4,0\n")
    parse_archive = hd.parse_archive
    def replaced_parse(path, **kwargs):
        ticks, meta = parse_archive(path, **kwargs)
        def changing_stream():
            target.write_bytes(replacement)
            try:
                yield from ticks
            finally:
                target.write_bytes(original)
        return changing_stream(), meta
    with patch.object(hd, "parse_archive", side_effect=replaced_parse):
        manifest = hd.build_manifest(target, record, "2026-12-15T00:00:00Z", expected_source_month=MONTH)
    assert manifest.row_count == 1  # The hash-bound original contains exactly one row.


def test_manifest_replay_binds_each_immutable_field(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    record = download(tmp_path, Response(data))
    manifest = hd.build_manifest(tmp_path / "out.zip", record, "2026-12-15T00:00:00Z",
                                 expected_source_month=MONTH)
    baseline = json.loads(json.dumps(asdict(manifest)))
    hd.validate_resume(manifest, baseline)
    for field in ("source_url", "final_url", "redirect_urls", "authority_refs", "http_status",
                  "content_type", "byte_count", "archive_sha256", "csv_member", "csv_sha256",
                  "csv_uncompressed_bytes", "status_member", "status_sha256", "status_uncompressed_bytes",
                  "parser_version", "schema_version", "source_month", "row_count",
                  "first_raw_timestamp", "last_raw_timestamp", "invalid_rows", "duplicate_rows",
                  "out_of_order_rows"):
        value = baseline[field]
        changed = ([*value, "changed"] if isinstance(value, list) else value + 1
                   if type(value) is int else str(value) + "changed")
        with pytest.raises(hd.HistDataError):
            hd.validate_resume(baseline, {**baseline, field: changed})
    for field in ("archive_sha256", "csv_sha256", "status_sha256", "csv_member", "status_member",
                  "csv_uncompressed_bytes", "status_uncompressed_bytes", "byte_count"):
        with pytest.raises(hd.HistDataError):
            hd.build_manifest(tmp_path / "out.zip", {**record, field: "changed"},
                              "2026-12-15T00:00:00Z", expected_source_month=MONTH)


def test_all_thirty_source_months_offline_roundtrip(tmp_path):
    # Exercise only the per-month adapter contract, not the EXP-020 acquisition job.
    months = [(2023 + (6 + i) // 12, (6 + i) % 12 + 1) for i in range(30)]
    assert months[0] == (2023, 7) and months[-1] == (2025, 12)
    for year, month in months:
        key = f"{year:04d}-{month:02d}"
        compact = key.replace("-", "")
        source = tmp_path / f"source-{compact}.zip"
        row = f"{compact}01 000000001,1,2,0\n".encode("ascii")
        with zipfile.ZipFile(source, "w", zipfile.ZIP_STORED) as archive:
            archive.writestr(f"DAT_ASCII_XAUUSD_T_{compact}.csv", row)
            archive.writestr("status.txt", b"synthetic")
        payload = source.read_bytes()
        response = Response(payload, length=len(payload))
        target = tmp_path / f"raw-{compact}.zip"
        with patch.object(hd, "_open_histdata", return_value=(response, (URL,))):
            record = hd.download_archive(URL, target, external_storage_root=tmp_path,
                                         expected_source_month=key, authority_refs=REFS)
        manifest = hd.build_manifest(target, record, "2026-12-15T00:00:00Z",
                                     expected_source_month=key)
        output = tmp_path / f"manifest-{compact}.json"
        hd.write_manifest(manifest, output, external_storage_root=tmp_path)
        hd.validate_resume(manifest, json.loads(output.read_text(encoding="utf-8")))
        assert manifest.source_month == key and manifest.row_count == 1
        assert manifest.archive_sha256 == hashlib.sha256(payload).hexdigest()


def test_both_roots_and_manifest_reject_repository(tmp_path):
    manifest_path = hd.REPOSITORY_ROOT / "forbidden.json"
    with pytest.raises(hd.HistDataError):
        hd._storage_target(manifest_path, tmp_path, ".json")
    with pytest.raises(hd.HistDataError):
        hd.write_manifest(None, manifest_path, external_storage_root=hd.REPOSITORY_ROOT)
    assert not manifest_path.exists()


def test_publish_race_preserves_existing_file(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    destination = tmp_path / "out.zip"
    def competing_writer(source, target):
        Path(target).write_bytes(b"existing")
        raise FileExistsError("synthetic competing publisher")
    with patch.object(hd.os, "link", side_effect=competing_writer):
        with pytest.raises(hd.HistDataError, match="appeared"):
            download(tmp_path, Response(data))
    assert destination.read_bytes() == b"existing"
    assert list(tmp_path.glob(".histdata-*")) == []


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="A writer with access to the storage directory can replace staging after its final hash")
def test_mutated_staging_file_is_not_published_after_hash_check(tmp_path):
    original = make_archive(tmp_path / "source.zip")
    replacement = make_archive(tmp_path / "replacement.zip", ROW.replace(b",1,2,", b",8,9,"))
    actual_link = os.link
    def replace_at_link(source, target):
        Path(source).write_bytes(replacement)
        actual_link(source, target)
    with patch.object(hd.os, "link", side_effect=replace_at_link):
        record = download(tmp_path, Response(original))
    assert (tmp_path / "out.zip").read_bytes() == original
    assert record["archive_sha256"] == hashlib.sha256(original).hexdigest()


def test_large_status_hash_uses_bounded_reads(tmp_path):
    path = tmp_path / "source.zip"
    status = b"x" * (3 * hd.BLOCK_SIZE + 7)
    make_archive(path, status=status)
    sizes = []
    original_read = zipfile.ZipExtFile.read
    def bounded_read(stream, size=-1):
        sizes.append(size)
        assert 0 <= size <= hd.BLOCK_SIZE
        return original_read(stream, size)
    with patch.object(zipfile.ZipExtFile, "read", bounded_read):
        ticks, meta = hd.parse_archive(path, expected_source_month=MONTH)
        assert len(list(ticks)) == 1
    assert sizes
    assert meta["status_sha256"] == hashlib.sha256(status).hexdigest()


def test_reparse_attribute_is_detected_without_symlink_privilege(tmp_path):
    info = SimpleNamespace(st_mode=0o040755, st_file_attributes=0x400)
    with patch.object(Path, "lstat", return_value=info):
        assert hd._is_reparse(tmp_path)
        with pytest.raises(hd.HistDataError, match="symlink or junction"):
            hd._check_path(tmp_path)


@pytest.mark.skipif(os.name != "nt", reason="Windows junctions only")
def test_windows_junction_root_and_manifest_rejected(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    junction = tmp_path / "junction"
    result = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(outside)],
                            capture_output=True, text=True)
    if result.returncode:
        pytest.skip("Windows could not create a test junction")
    try:
        with pytest.raises(hd.HistDataError, match="symlink or junction"):
            hd._storage_target(junction / "out.json", tmp_path, ".json")
        with pytest.raises(hd.HistDataError, match="symlink or junction"):
            hd._storage_target(outside / "out.json", junction, ".json")
    finally:
        os.rmdir(junction)


class SyntheticHTTPS(urllib.request.HTTPSHandler):
    def __init__(self, routes, calls):
        super().__init__()
        self.routes, self.calls = routes, calls

    def https_open(self, request):
        url = request.full_url
        self.calls.append(url)
        status, location = self.routes[url]
        headers = Message()
        if location:
            headers["Location"] = location
        response = addinfourl(io.BytesIO(b""), headers, url, status)
        response.msg = "synthetic"
        return response


class NoHTTP(urllib.request.HTTPHandler):
    def http_open(self, request):
        raise AssertionError("network access prohibited")


def test_redirect_chain_is_checked_before_following():
    calls = []
    routes = {URL: (302, "https://histdata.com/next?secret=redacted"),
              "https://histdata.com/next?secret=redacted": (302, "https://evil.example/x")}
    build_opener = urllib.request.build_opener
    def offline_opener(handler):
        return build_opener(urllib.request.ProxyHandler({}), handler, SyntheticHTTPS(routes, calls), NoHTTP())
    with patch.object(hd.urllib.request, "build_opener", side_effect=offline_opener):
        with pytest.raises(hd.HistDataError):
            hd._open_histdata(urllib.request.Request(URL), 1)
    assert calls == [URL, "https://histdata.com/next?secret=redacted"]


def test_allowed_redirect_chain_is_recorded_without_query_secrets():
    calls = []
    final = "https://histdata.com/next?secret=redacted"
    routes = {URL: (302, final), final: (200, None)}
    build_opener = urllib.request.build_opener
    def offline_opener(handler):
        return build_opener(urllib.request.ProxyHandler({}), handler, SyntheticHTTPS(routes, calls), NoHTTP())
    with patch.object(hd.urllib.request, "build_opener", side_effect=offline_opener):
        response, chain = hd._open_histdata(urllib.request.Request(URL), 1)
        response.close()
    assert calls == [URL, final]
    assert chain == (URL, "https://histdata.com/next")


@pytest.mark.parametrize("length", ["", "-1", "+1", "1.0", "1, 1", "１２", "9" * 21])
def test_malformed_content_length_is_rejected_without_publication(tmp_path, length):
    data = make_archive(tmp_path / "source.zip")
    response = Response(data)
    response.headers["Content-Length"] = length
    with pytest.raises(hd.HistDataError, match="Content-Length"):
        download(tmp_path, response)
    assert response.closed
    assert not (tmp_path / "out.zip").exists()
    assert not list(tmp_path.glob(".histdata-*"))


def test_duplicate_or_ambiguous_length_is_rejected(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    headers = Message()
    headers["Content-Type"] = "application/zip"
    headers["Content-Length"] = str(len(data))
    headers["Content-Length"] = str(len(data))
    response = Response(data)
    response.headers = headers
    with pytest.raises(hd.HistDataError, match="Content-Length"):
        download(tmp_path, response)
    response = Response(data, length=len(data))
    response.headers["Transfer-Encoding"] = "chunked"
    with pytest.raises(hd.HistDataError, match="ambiguous"):
        download(tmp_path, response)
    assert not (tmp_path / "out.zip").exists()


@pytest.mark.parametrize("advertise", [False, True])
def test_complete_response_with_optional_length_is_published(tmp_path, advertise):
    data = make_archive(tmp_path / "source.zip")
    response = Response(data, length=len(data) if advertise else None)
    record = download(tmp_path, response)
    assert record["byte_count"] == len(data)
    assert (tmp_path / "out.zip").read_bytes() == data


def test_response_exceeding_advertised_length_is_rejected(tmp_path):
    data = make_archive(tmp_path / "source.zip")
    with pytest.raises(hd.HistDataError, match="Content-Length mismatch"):
        download(tmp_path, Response(data, length=len(data) - 1))
    assert not (tmp_path / "out.zip").exists()
    assert not list(tmp_path.glob(".histdata-*"))


def test_snapshot_hash_and_ticks_survive_in_place_rewrite(tmp_path):
    path = tmp_path / "source.zip"
    original = make_archive(path)
    ticks, meta = hd.parse_archive(path, expected_source_month=MONTH)
    make_archive(path, ROW.replace(b",1,2,", b",3,4,"))
    assert meta["archive_sha256"] == hashlib.sha256(original).hexdigest()
    assert meta["byte_count"] == len(original)
    assert [tick.bid for tick in ticks] == [Decimal("1")]


def test_snapshot_closes_when_iteration_stops_early_or_fails(tmp_path):
    real_snapshot = hd._archive_snapshot
    handles = []
    def capture(path):
        result = real_snapshot(path)
        handles.append(result[0])
        return result
    path = tmp_path / "source.zip"
    make_archive(path, ROW + ROW.replace(b"000000001", b"000000002"))
    with patch.object(hd, "_archive_snapshot", side_effect=capture):
        ticks, _ = hd.parse_archive(path, expected_source_month=MONTH)
        next(ticks)
        assert not handles[-1].closed
        ticks.close()
        assert handles[-1].closed
        make_archive(path, b"malformed\n")
        ticks, _ = hd.parse_archive(path, expected_source_month=MONTH)
        with pytest.raises(hd.HistDataError):
            list(ticks)
        assert handles[-1].closed


def test_changed_download_is_not_published_after_snapshot_validation(tmp_path):
    original = make_archive(tmp_path / "source.zip")
    replacement = make_archive(tmp_path / "replacement.zip", ROW.replace(b",1,2,", b",3,4,"))
    parse = hd.parse_archive

    def replace_after_snapshot(path, **kwargs):
        ticks, meta = parse(path, **kwargs)
        Path(path).write_bytes(replacement)
        return ticks, meta

    with patch.object(hd, "parse_archive", side_effect=replace_after_snapshot):
        with pytest.raises(hd.HistDataError, match="changed before publication"):
            download(tmp_path, Response(original))
    assert not (tmp_path / "out.zip").exists()
    assert not list(tmp_path.glob(".histdata-*"))
