"""Independent adversarial probes for EXP-010-R1 (synthetic data only)."""
import errno
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from src.exploratory.histdata.adapter import (
    HistDataError, download_archive, parse_archive, validate_resume,
)


def archive(path, rows=b"20240101 000000001,1,2,0\n", name="DAT_ASCII_XAUUSD_T_202401.csv"):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, rows)
        z.writestr("status.txt", "synthetic")
    return path


class Response:
    status = 200
    headers = {"Content-Type": "application/zip"}
    def __init__(self, data): self.data, self.pos = data, 0
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self, size):
        chunk = self.data[self.pos:self.pos + size]
        self.pos += len(chunk)
        return chunk


class IndependentQA(unittest.TestCase):
    def setUp(self): self.root = Path(tempfile.mkdtemp())

    def test_nonadjacent_same_timestamp_different_tick_is_accepted(self):
        p = archive(self.root / "x.zip", b"20240101 000000001,1,2,0\n20240101 000000001,1,3,0\n20240101 000000001,1,2,0\n")
        ticks, _ = parse_archive(p)
        self.assertEqual(len(list(ticks)), 3)  # current code misses non-adjacent duplicates

    def test_blank_only_csv_is_accepted_as_zero_rows(self):
        p = archive(self.root / "blank.zip", b" \n\t\n")
        ticks, _ = parse_archive(p)
        self.assertEqual(list(ticks), [])

    def test_resume_missing_version_keys_can_pass(self):
        values = {k: "v" for k in ("source_url", "archive_sha256", "csv_sha256", "status_sha256", "parser_version", "schema_version", "source_month", "authority_refs")}
        validate_resume(values, values)  # version values are not compared to current implementation constants

    def test_redirect_is_followed_without_revalidating_final_host(self):
        payload = (self.root / "payload.zip")
        archive(payload)
        with patch("urllib.request.urlopen", return_value=Response(payload.read_bytes())) as opened:
            download_archive("https://www.histdata.com/start", self.root / "out.zip")
            self.assertEqual(opened.call_args.args[0].full_url, "https://www.histdata.com/start")

    def test_failed_body_does_not_publish_or_leave_temp(self):
        with patch("urllib.request.urlopen", return_value=Response(b"partial")):
            with self.assertRaises(HistDataError): download_archive("https://www.histdata.com/x", self.root / "fail.zip")
        self.assertFalse((self.root / "fail.zip").exists())
        self.assertEqual(list(self.root.glob(".histdata-*")), [])

    def test_external_symlink_parent_resolves_and_is_accepted(self):
        outside = self.root / "outside"; outside.mkdir()
        link = self.root / "link"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314 or error.errno in (errno.EPERM, errno.EACCES):
                self.skipTest(f"symlink creation not permitted by this Windows account: {error}")
            raise
        with patch("urllib.request.urlopen", return_value=Response(b"bad")):
            with self.assertRaises(HistDataError): download_archive("https://www.histdata.com/x", link / "out.zip")
        self.assertEqual(list(outside.iterdir()), [])

    def test_arbitrary_destination_is_accepted_without_external_storage_policy(self):
        # The adapter has no repository-root or external-storage contract input.
        payload = self.root / "payload.zip"
        archive(payload)
        destination = self.root / "caller-chosen" / "out.zip"
        with patch("urllib.request.urlopen", return_value=Response(payload.read_bytes())):
            result = download_archive("https://www.histdata.com/x", destination)
        self.assertTrue(destination.exists())
        self.assertEqual(result["archive_sha256"], hashlib.sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__": unittest.main()
