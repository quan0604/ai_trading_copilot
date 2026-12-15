import hashlib
import json
import tempfile
import unittest
import zipfile
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

from src.exploratory.histdata.adapter import (
    HistDataError, PARSER_VERSION, SCHEMA_VERSION, build_manifest,
    download_archive, parse_archive, validate_resume, write_manifest,
)

MONTH = "2024-01"
URL = "https://www.histdata.com/download"
REFS = ("R1-EXP-001", "RESEARCH_PROTOCOL:v1.1")
ROWS = b"20240101 000000001,2000.123456,2000.223456,0\n\n20240131 235959999,2000,2001,0\n"


def makezip(path, rows=ROWS, member="DAT_ASCII_XAUUSD_T_202401.csv", status=True):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(member, rows)
        if status:
            archive.writestr("status.txt", b"synthetic status")
    return path.read_bytes()


class Response:
    status = 200
    headers = {"Content-Type": "application/zip"}

    def __init__(self, data, url=URL):
        self.data, self.url, self.pos = data, url, 0
        self.closed = False

    def geturl(self):
        return self.url

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def read(self, size):
        block = self.data[self.pos:self.pos + size]
        self.pos += len(block)
        return block


class HistDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def download(self, data, destination=None, url=URL, **kwargs):
        response = Response(data, url)
        with patch("src.exploratory.histdata.adapter._open_histdata",
                   return_value=(response, (url.split("?")[0],))):
            return download_archive(url, destination or self.root / "download.zip",
                                    external_storage_root=self.root, expected_source_month=MONTH,
                                    authority_refs=REFS, **kwargs)

    def test_raw_timestamp_decimal_and_physical_sequence(self):
        path = self.root / "ok.zip"
        makezip(path)
        ticks, meta = parse_archive(path, expected_source_month=MONTH)
        rows = list(ticks)
        self.assertEqual([x.source_row_seq for x in rows], [1, 3])
        self.assertEqual(rows[0].source_timestamp_text, "20240101 000000001")
        self.assertEqual(str(rows[0].bid), "2000.123456")
        self.assertEqual(meta["source_month"], MONTH)

    def test_invalid_timestamp_quotes_and_order(self):
        for row in (b"2024.01.01 00:00:00.001,1,2,0\n",
                    b"20240230 000000001,1,2,0\n",
                    b"20240101 000000001,2,1,0\n",
                    b"20240101 000000001,NaN,2,0\n",
                    b"20240101 000000001,1,Infinity,0\n",
                    b"20240101 000000001,1,2,0,extra\n",
                    b"20240101 000000002,1,2,0\n20240101 000000001,1,2,0\n"):
            with self.subTest(row=row):
                path = self.root / "bad.zip"
                makezip(path, row)
                with self.assertRaises(HistDataError):
                    list(parse_archive(path, expected_source_month=MONTH)[0])

    def test_archive_structure_month_and_status(self):
        path = self.root / "bad.zip"
        for kwargs in ({"rows": b""}, {"member": "../DAT_ASCII_XAUUSD_T_202401.csv"},
                       {"member": "DAT_ASCII_XAUUSD_T_202402.csv"}, {"status": False}):
            with self.subTest(kwargs=kwargs):
                makezip(path, **kwargs)
                with self.assertRaises(HistDataError):
                    list(parse_archive(path, expected_source_month=MONTH)[0])
        makezip(path, b"20240201 000000001,1,2,0\n")
        with self.assertRaisesRegex(HistDataError, "month"):
            list(parse_archive(path, expected_source_month=MONTH)[0])
        for month in ("2024-13", "202401", "", "0000-01"):
            with self.assertRaises(HistDataError):
                parse_archive(path, expected_source_month=month)

    def test_download_manifest_resume_roundtrip(self):
        data = makezip(self.root / "source.zip")
        record = self.download(data, url=URL + "?token=secret", form_data={"tk": "secret"})
        self.assertNotIn("secret", str(record))
        self.assertEqual(record["archive_sha256"], hashlib.sha256(data).hexdigest())
        manifest = build_manifest(self.root / "download.zip", record, "2026-12-15T00:00:00Z",
                                  expected_source_month=MONTH)
        self.assertEqual(manifest.row_count, 2)
        self.assertEqual(manifest.status_uncompressed_bytes, len(b"synthetic status"))
        self.assertEqual(manifest.authority_refs, REFS)
        self.assertEqual(manifest.parser_version, PARSER_VERSION)
        self.assertEqual(manifest.schema_version, SCHEMA_VERSION)
        output = self.root / "manifest.json"
        write_manifest(manifest, output, external_storage_root=self.root)
        saved = json.loads(output.read_text(encoding="utf-8"))
        validate_resume(manifest, saved)
        with self.assertRaises(HistDataError):
            write_manifest(manifest, output, external_storage_root=self.root)
        with self.assertRaisesRegex(HistDataError, "mismatch"):
            build_manifest(self.root / "download.zip", {**record, "byte_count": 1}, "2026-12-15T00:00:00Z",
                           expected_source_month=MONTH)
        for field in ("csv_sha256", "status_sha256", "csv_member", "status_uncompressed_bytes", "source_month"):
            with self.subTest(field=field), self.assertRaises(HistDataError):
                build_manifest(self.root / "download.zip", {**record, field: "wrong"}, "2026-12-15T00:00:00Z",
                               expected_source_month=MONTH)

    def test_resume_binds_current_versions_and_all_manifest_fields(self):
        data = makezip(self.root / "source.zip")
        record = self.download(data)
        manifest = build_manifest(self.root / "download.zip", record, "2026-12-15T00:00:00Z", expected_source_month=MONTH)
        baseline = asdict(manifest)
        validate_resume(baseline, baseline)
        for field in ("parser_version", "schema_version", "authority_refs", "archive_sha256",
                      "source_month", "final_url", "redirect_urls", "row_count", "csv_member"):
            with self.subTest(field=field):
                missing = dict(baseline)
                del missing[field]
                with self.assertRaises(HistDataError):
                    validate_resume(missing, baseline)
        for field in ("parser_version", "schema_version"):
            old = {**baseline, field: "old"}
            with self.assertRaisesRegex(HistDataError, field):
                validate_resume(old, old)
        with self.assertRaises(HistDataError):
            validate_resume(baseline, {**baseline, "authority_refs": ["different"]})

    def test_failed_download_never_publishes_or_overwrites(self):
        for data in (b"not zip", makezip(self.root / "source.zip", b" \n\t\n"),
                     makezip(self.root / "source.zip", b"20240201 000000001,1,2,0\n")):
            with self.subTest(data=data[:8]), self.assertRaises(HistDataError):
                self.download(data)
            self.assertFalse((self.root / "download.zip").exists())
            self.assertEqual(list(self.root.glob(".histdata-*")), [])
        target = self.root / "download.zip"
        target.write_bytes(b"keep")
        with self.assertRaisesRegex(HistDataError, "already exists"):
            self.download(b"bad")
        self.assertEqual(target.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
