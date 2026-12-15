"""Regression and adversarial checks for EXP-010-R2, using synthetic data only."""
import errno
import os
import subprocess
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from src.exploratory.histdata import adapter as hd
from test_exp010_histdata import MONTH, REFS, URL, Response, makezip


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_blank_only_archive_rejected_on_exhaustion(self):
        path = self.root / "blank.zip"
        makezip(path, b" \n\t\r\n")
        with self.assertRaisesRegex(hd.HistDataError, "empty"):
            list(hd.parse_archive(path, expected_source_month=MONTH)[0])

    def test_nonadjacent_duplicate_and_numeric_equivalence_rejected(self):
        path = self.root / "dup.zip"
        makezip(path, b"20240101 000000001,1,2,0\n20240101 000000001,1,3,0\n20240101 000000001,1.0,2.0,0.0\n")
        with self.assertRaisesRegex(hd.HistDataError, "duplicate"):
            list(hd.parse_archive(path, expected_source_month=MONTH)[0])

    def test_timestamp_group_memory_limit_fails_closed_and_resets(self):
        path = self.root / "limit.zip"
        rows = (b"20240101 000000001,1,2,0\n20240101 000000001,1,3,0\n"
                b"20240101 000000001,1,4,0\n")
        makezip(path, rows)
        with patch.object(hd, "MAX_TICKS_PER_TIMESTAMP", 2):
            with self.assertRaisesRegex(hd.HistDataError, "memory limit"):
                list(hd.parse_archive(path, expected_source_month=MONTH)[0])
            makezip(path, rows.replace(b"000000001,1,4", b"000000002,1,4"))
            self.assertEqual(len(list(hd.parse_archive(path, expected_source_month=MONTH)[0])), 3)

    def test_redirect_rejected_before_follow(self):
        handler = hd._HistDataRedirects(URL)
        req = urllib.request.Request(URL)
        for url in ("http://www.histdata.com/x", "https://evil.example/x",
                    "https://www.histdata.com.evil.example/x", "https://user@www.histdata.com/x",
                    "https://www.histdata.com:444/x", "file:///etc/passwd"):
            with self.subTest(url=url), self.assertRaises(hd.HistDataError):
                handler.redirect_request(req, None, 302, "Found", {}, url)
        self.assertEqual(handler.provenance, [URL])
        redirected = handler.redirect_request(req, None, 302, "Found", {},
                                              "https://histdata.com/next?token=secret")
        self.assertEqual(redirected.full_url, "https://histdata.com/next?token=secret")
        self.assertEqual(handler.provenance, [URL, "https://histdata.com/next"])
        with self.assertRaises(hd.HistDataError):
            handler.redirect_request(redirected, None, 302, "Found", {}, "https://evil.example/x")

    def test_final_response_must_match_validated_chain(self):
        for final in ("https://evil.example/x", "http://www.histdata.com/x",
                      "https://www.histdata.com/unrecorded"):
            response = Response(b"bad", final)
            with self.subTest(final=final), patch.object(hd.urllib.request, "build_opener") as opener:
                opener.return_value.open.return_value = response
                with self.assertRaises(hd.HistDataError):
                    hd._open_histdata(urllib.request.Request(URL), 1)
                self.assertTrue(response.closed)

    def test_download_rejects_unrecorded_final_before_writing(self):
        response = Response(b"bad", "https://histdata.com/unrecorded")
        with patch.object(hd, "_open_histdata", return_value=(response, (URL,))):
            with self.assertRaisesRegex(hd.HistDataError, "provenance"):
                hd.download_archive(URL, self.root / "out.zip", external_storage_root=self.root,
                                    expected_source_month=MONTH, authority_refs=REFS)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_external_root_required_and_containment_enforced(self):
        repo = hd.REPOSITORY_ROOT
        kwargs = {"expected_source_month": MONTH, "authority_refs": REFS}
        with self.assertRaises(TypeError):
            hd.download_archive(URL, self.root / "out.zip", **kwargs)
        with patch.object(hd, "_open_histdata") as network:
            for root, target in ((repo, repo / "out.zip"), (self.root, repo / "out.zip"),
                                 (self.root, self.root / ".." / "out.zip"),
                                 (self.root / "missing", self.root / "missing" / "out.zip"),
                                 (self.root, Path("relative.zip"))):
                with self.subTest(root=root, target=target), self.assertRaises(hd.HistDataError):
                    hd.download_archive(URL, target, external_storage_root=root, **kwargs)
            network.assert_not_called()

    def test_unsafe_windows_names_rejected_before_network(self):
        for name in ("CON .zip", "NUL.zip", "COM1.zip", "file.zip:stream", "bad?.zip",
                     "trailing. ", "LPT¹.zip"):
            with self.subTest(name=name), self.assertRaises(hd.HistDataError):
                hd._check_path(self.root / name)

    def test_content_type_is_restricted_and_parameters_are_not_saved(self):
        path = self.root / "source.zip"
        data = makezip(path)
        response = Response(data)
        response.headers = {"Content-Type": "application/zip; token=secret"}
        with patch.object(hd, "_open_histdata", return_value=(response, (URL,))):
            record = hd.download_archive(URL, self.root / "out.zip", external_storage_root=self.root,
                                         expected_source_month=MONTH, authority_refs=REFS)
        self.assertEqual(record["content_type"], "application/zip")
        self.assertNotIn("secret", str(record))
        response = Response(data)
        response.headers = {"Content-Type": "text/html; note=zip"}
        with patch.object(hd, "_open_histdata", return_value=(response, (URL,))):
            with self.assertRaisesRegex(hd.HistDataError, "content type"):
                hd.download_archive(URL, self.root / "bad.zip", external_storage_root=self.root,
                                    expected_source_month=MONTH, authority_refs=REFS)
        self.assertFalse((self.root / "bad.zip").exists())

    def test_symlink_parent_rejected_when_supported(self):
        outside = self.root / "outside"
        outside.mkdir()
        link = self.root / "link"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314 or exc.errno in (errno.EPERM, errno.EACCES):
                self.skipTest("Windows account lacks symbolic-link privilege")
            raise
        with self.assertRaisesRegex(hd.HistDataError, "symlink or junction"):
            hd._storage_target(link / "out.zip", self.root)

    @unittest.skipUnless(os.name == "nt", "Windows junction check")
    def test_windows_junction_parent_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        junction = self.root / "junction"
        result = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(outside)],
                                capture_output=True, text=True)
        if result.returncode:
            self.skipTest("Windows could not create a test junction")
        try:
            with self.assertRaisesRegex(hd.HistDataError, "symlink or junction"):
                hd._storage_target(junction / "out.zip", self.root)
        finally:
            os.rmdir(junction)

    def test_status_hash_is_streamed(self):
        path = self.root / "status.zip"
        makezip(path)
        with patch.object(hd.zipfile.ZipFile, "read", side_effect=AssertionError("unbounded read")):
            _, meta = hd.parse_archive(path, expected_source_month=MONTH)
        self.assertEqual(meta["status_sha256"], __import__("hashlib").sha256(b"synthetic status").hexdigest())

    def test_retrieval_timestamp_requires_explicit_utc(self):
        for value in (None, "now", "2026-12-15T00:00:00", "2026-12-15T00:00:00+07:00"):
            with self.subTest(value=value), self.assertRaises(hd.HistDataError):
                hd._retrieval_utc(value)
        self.assertEqual(hd._retrieval_utc("2026-12-15T00:00:00Z"), "2026-12-15T00:00:00Z")

    def test_line_size_limit_and_invalid_refs(self):
        path = self.root / "long.zip"
        makezip(path, b"x" * (hd.MAX_LINE_BYTES + 1))
        with self.assertRaisesRegex(hd.HistDataError, "size limit"):
            list(hd.parse_archive(path, expected_source_month=MONTH)[0])
        for refs in (None, "", [], [""], ["a", "a"]):
            with self.assertRaises(hd.HistDataError):
                hd._authority_refs(refs)


if __name__ == "__main__":
    unittest.main()
