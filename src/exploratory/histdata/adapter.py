"""HistData Generic ASCII tick validation. Source timestamps remain unchanged."""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import stat
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import BinaryIO, Iterator

PARSER_VERSION = "1.2.1"
SCHEMA_VERSION = "histdata-generic-ascii-tick-v1"
MAX_TICKS_PER_TIMESTAMP = 100_000
MAX_LINE_BYTES = 64 * 1024
BLOCK_SIZE = 1024 * 1024
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
HOSTS = frozenset({"www.histdata.com", "histdata.com"})


class HistDataError(ValueError):
    pass


@dataclass(frozen=True)
class Tick:
    source_timestamp_text: str
    source_row_seq: int
    bid: Decimal
    ask: Decimal
    source_volume_raw: Decimal
    source_member: str


@dataclass(frozen=True)
class ArchiveManifest:
    source_url: str
    final_url: str
    redirect_urls: tuple[str, ...]
    authority_refs: tuple[str, ...]
    retrieved_utc: str
    http_status: int
    content_type: str
    byte_count: int
    archive_sha256: str
    csv_member: str
    csv_sha256: str
    csv_uncompressed_bytes: int
    status_member: str
    status_uncompressed_bytes: int
    status_sha256: str
    parser_version: str
    schema_version: str
    source_month: str
    row_count: int
    first_raw_timestamp: str
    last_raw_timestamp: str
    invalid_rows: int
    duplicate_rows: int
    out_of_order_rows: int


def _month(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) or value[:4] == "0000":
        raise HistDataError("expected source_month must be YYYY-MM")
    return value


def _safe_member(name: str) -> bool:
    p = PurePosixPath(name)
    return bool(p.parts) and not p.is_absolute() and ".." not in p.parts and "\\" not in name and not re.match(r"^[A-Za-z]:", name)


def _decimal(value: str, label: str, row: int) -> Decimal:
    try:
        d = Decimal(value)
    except InvalidOperation as exc:
        raise HistDataError(f"row {row}: invalid {label}") from exc
    if not d.is_finite():
        raise HistDataError(f"row {row}: non-finite {label}")
    return d


def _iter_csv(stream: BinaryIO, member: str, month: str) -> Iterator[Tick]:
    previous = None
    seen = set()
    seq = 0
    count = 0
    while raw := stream.readline(MAX_LINE_BYTES + 1):
        seq += 1
        if len(raw) > MAX_LINE_BYTES:
            raise HistDataError(f"row {seq}: line exceeds size limit")
        try:
            line = raw.decode("ascii").strip()
        except UnicodeDecodeError as exc:
            raise HistDataError(f"row {seq}: non-ASCII data") from exc
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4:
            raise HistDataError(f"row {seq}: expected four fields")
        ts, bs, ask_s, vol_s = parts
        if not re.fullmatch(r"[0-9]{8} [0-9]{9}", ts):
            raise HistDataError(f"row {seq}: timestamp must be YYYYMMDD HHMMSSNNN")
        try:
            datetime.strptime(ts[:8] + ts[9:15], "%Y%m%d%H%M%S")
        except ValueError as exc:
            raise HistDataError(f"row {seq}: invalid source timestamp") from exc
        if ts[:6] != month.replace("-", ""):
            raise HistDataError("tick timestamp outside expected source month")
        bid, ask, vol = (_decimal(bs, "Bid", seq), _decimal(ask_s, "Ask", seq), _decimal(vol_s, "Volume", seq))
        if bid <= 0 or ask <= 0 or ask < bid:
            raise HistDataError(f"row {seq}: invalid Bid/Ask")
        if previous is not None and ts < previous:
            raise HistDataError(f"row {seq}: out-of-order timestamp")
        if ts != previous:
            seen.clear()
        key = (bid, ask, vol)
        if key in seen:
            raise HistDataError(f"row {seq}: duplicate tick")
        if len(seen) >= MAX_TICKS_PER_TIMESTAMP:
            raise HistDataError(f"row {seq}: timestamp group exceeds memory limit")
        seen.add(key)
        previous = ts
        count += 1
        yield Tick(ts, seq, bid, ask, vol, member)
    if count == 0:
        raise HistDataError("empty tick archive")


def _hash_stream(stream: BinaryIO) -> str:
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(BLOCK_SIZE), b""):
        digest.update(block)
    return digest.hexdigest()


def _archive_snapshot(path: Path):
    # Copy once into a private temporary file. All subsequent reads use this
    # file object, even if the original path is replaced or modified.
    temp_root = Path(tempfile.gettempdir())
    _storage_target(temp_root / ".histdata-snapshot.zip", temp_root)
    snapshot = tempfile.TemporaryFile(mode="w+b", dir=temp_root)
    digest = hashlib.sha256()
    size = 0
    try:
        with path.open("rb") as source:
            while block := source.read(BLOCK_SIZE):
                snapshot.write(block)
                digest.update(block)
                size += len(block)
        snapshot.flush()
        snapshot.seek(0)
        return snapshot, digest.hexdigest(), size
    except Exception:
        snapshot.close()
        raise


def parse_archive(path: str | Path, *, expected_source_month: str) -> tuple[Iterator[Tick], dict]:
    month = _month(expected_source_month)
    snapshot = None
    try:
        snapshot, archive_hash, archive_size = _archive_snapshot(Path(path))
        with zipfile.ZipFile(snapshot) as zf:
            if zf.testzip():
                raise HistDataError("ZIP CRC failure")
            infos = zf.infolist()
            if not infos or any(not _safe_member(i.filename) for i in infos):
                raise HistDataError("unsafe ZIP member path")
            csvs = [i for i in infos if i.filename.lower().endswith(".csv")]
            statuses = [i for i in infos if i.filename.lower().endswith(".txt")]
            if len(csvs) != 1 or len(statuses) != 1:
                raise HistDataError("expected exactly one CSV and one status TXT")
            ci, status = csvs[0], statuses[0]
            match = re.fullmatch(r"DAT_ASCII_XAUUSD_T_([0-9]{6})\.csv", PurePosixPath(ci.filename).name, re.I)
            if not match:
                raise HistDataError("unexpected HistData CSV member name")
            if match.group(1) != month.replace("-", ""):
                raise HistDataError("archive outside expected source month")
            if ci.file_size == 0:
                raise HistDataError("empty tick archive")
            with zf.open(ci) as stream:
                csv_hash = _hash_stream(stream)
            with zf.open(status) as stream:
                status_hash = _hash_stream(stream)
            meta = {"archive_sha256": archive_hash, "byte_count": archive_size,
                    "csv_member": ci.filename, "csv_sha256": csv_hash,
                    "csv_uncompressed_bytes": ci.file_size, "status_member": status.filename,
                    "status_sha256": status_hash, "status_uncompressed_bytes": status.file_size,
                    "source_month": month,
                    "quality_counters": {"invalid_rows": 0, "duplicate_rows": 0, "out_of_order_rows": 0}}

        def iterator():
            try:
                with zipfile.ZipFile(snapshot) as archive, archive.open(ci.filename) as stream:
                    yield from _iter_csv(stream, ci.filename, month)
            except (zipfile.BadZipFile, OSError) as exc:
                raise HistDataError("invalid or inaccessible ZIP archive") from exc
            finally:
                snapshot.close()

        return iterator(), meta
    except (zipfile.BadZipFile, OSError) as exc:
        if snapshot is not None:
            snapshot.close()
        raise HistDataError("invalid or inaccessible ZIP archive") from exc
    except Exception:
        if snapshot is not None:
            snapshot.close()
        raise


def _histdata_url(url: str) -> str:
    """Validate transport URLs and return a provenance URL without query secrets."""
    if not isinstance(url, str):
        raise HistDataError("URL must use an allowed HistData HTTPS host")
    try:
        parsed = urllib.parse.urlsplit(url)
        valid = (isinstance(url, str) and not any(ord(c) <= 32 or ord(c) == 127 for c in url)
                 and parsed.scheme == "https" and parsed.hostname in HOSTS
                 and parsed.username is None and parsed.password is None
                 and parsed.port in (None, 443) and not parsed.fragment)
    except (ValueError, TypeError):
        valid = False
    if not valid:
        raise HistDataError("URL must use an allowed HistData HTTPS host")
    return urllib.parse.urlunsplit(("https", parsed.hostname, parsed.path or "/", "", ""))


class _HistDataRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, initial_url: str):
        super().__init__()
        self.last_url = initial_url
        self.provenance = [_histdata_url(initial_url)]

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_url = _histdata_url(newurl)
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            self.last_url = redirected.full_url
            self.provenance.append(safe_url)
        return redirected


def _open_histdata(req, timeout):
    redirects = _HistDataRedirects(req.full_url)
    opener = urllib.request.build_opener(redirects)
    try:
        response = opener.open(req, timeout=timeout)
    except (urllib.error.URLError, OSError, ValueError):
        raise HistDataError("HistData HTTP request failed") from None
    try:
        _histdata_url(response.geturl())
        if response.geturl() != redirects.last_url:
            raise HistDataError("unverified final response URL")
    except Exception:
        response.close()
        raise
    return response, tuple(redirects.provenance)


def _authority_refs(value) -> tuple[str, ...]:
    if (not isinstance(value, (list, tuple)) or not value
            or any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in value)
            or len(set(value)) != len(value)):
        raise HistDataError("authority_refs must contain unique nonempty references")
    return tuple(value)


def _is_reparse(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _check_path(path: Path) -> None:
    # Reject ambiguous Windows paths even when tests run on another OS.
    raw = str(path)
    win = PureWindowsPath(raw)
    if (not path.is_absolute() or raw.startswith(("\\\\", "//", "\\?\\", "\\.\\"))
            or ".." in path.parts or (os.name == "nt" and not win.drive)):
        raise HistDataError("storage path must be an absolute local path without traversal")
    parts = path.parts[1:]
    for part in parts:
        stem = part.split(".", 1)[0].rstrip(" ")
        reserved = re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³])", stem)
        if (part.endswith((" ", ".")) or any(c in '<>:"|?*' or ord(c) < 32 for c in part)
                or reserved):
            raise HistDataError("unsafe Windows storage path")
    for ancestor in reversed((path, *path.parents)):
        try:
            if _is_reparse(ancestor):
                raise HistDataError("symlink or junction in storage path")
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise HistDataError("cannot inspect storage path") from exc


def _repository_roots() -> tuple[Path, ...]:
    # Include the main checkout and all registered worktrees of this repository.
    try:
        result = subprocess.run(
            ["git", "-C", str(REPOSITORY_ROOT), "worktree", "list", "--porcelain", "-z"],
            check=True, capture_output=True,
        )
        roots = tuple(Path(os.fsdecode(item[9:])).resolve() for item in result.stdout.split(b"\0")
                      if item.startswith(b"worktree "))
    except (OSError, subprocess.CalledProcessError) as exc:
        raise HistDataError("cannot verify repository worktrees") from exc
    if not roots or REPOSITORY_ROOT not in roots:
        raise HistDataError("cannot verify repository worktrees")
    return roots


def _storage_target(destination: str | Path, external_storage_root: str | Path, suffix=".zip") -> tuple[Path, Path]:
    root = Path(external_storage_root)
    target = Path(destination)
    _check_path(root)
    _check_path(target)
    if not root.is_dir() or target.suffix.lower() != suffix:
        raise HistDataError("external storage root must exist and destination must have the required suffix")
    root = root.resolve(strict=True)
    target = target.resolve(strict=False)
    for repo in _repository_roots():
        if root == repo or root.is_relative_to(repo) or repo.is_relative_to(root):
            raise HistDataError("external storage root overlaps repository")
        if target.is_relative_to(repo):
            raise HistDataError("destination overlaps repository")
    if target == root or not target.is_relative_to(root):
        raise HistDataError("destination must be inside external storage root")
    return root, target


def _provenance(record: dict) -> tuple[str, str, tuple[str, ...]]:
    try:
        source, final = record["source_url"], record["final_url"]
        chain = record["redirect_urls"]
        if not isinstance(chain, (tuple, list)) or not chain:
            raise HistDataError("missing redirect provenance")
        for url in (source, final, *chain):
            if _histdata_url(url) != url:
                raise HistDataError("provenance URL must be sanitized")
        if chain[0] != source or chain[-1] != final:
            raise HistDataError("redirect provenance mismatch")
        return source, final, tuple(chain)
    except (KeyError, TypeError) as exc:
        raise HistDataError("missing URL provenance") from exc


def _content_length(headers) -> int | None:
    if hasattr(headers, "get_all"):
        values = headers.get_all("Content-Length", [])
    else:
        value = headers.get("Content-Length")
        values = [] if value is None else [value]
    if not values:
        return None
    if headers.get("Transfer-Encoding") is not None:
        raise HistDataError("ambiguous HTTP length")
    if len(values) != 1 or not isinstance(values[0], str):
        raise HistDataError("invalid HTTP Content-Length")
    value = values[0].strip(" \t")
    if not re.fullmatch(r"[0-9]{1,20}", value):
        raise HistDataError("invalid HTTP Content-Length")
    return int(value)


def download_archive(url: str, destination: str | Path, *, external_storage_root: str | Path,
                     expected_source_month: str, authority_refs, timeout: float = 60,
                     form_data: dict | None = None) -> dict:
    """Validate a mocked or authorized response before no-overwrite publication."""
    source = _histdata_url(url)
    month = _month(expected_source_month)
    refs = _authority_refs(authority_refs)
    root, target = _storage_target(destination, external_storage_root)
    if target.exists() or target.is_symlink():
        raise HistDataError("destination already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    _storage_target(target, root)
    body = urllib.parse.urlencode(form_data).encode() if form_data is not None else None
    headers = {"User-Agent": "EXP-010 research adapter"}
    if body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body is not None else "GET")
    tmp = None
    publish_tmp = None
    try:
        response, chain = _open_histdata(req, timeout)
        with response as resp:
            final = _histdata_url(resp.geturl())
            provenance = {"source_url": source, "final_url": final, "redirect_urls": chain}
            _provenance(provenance)
            if resp.status != 200:
                raise HistDataError(f"HTTP status {resp.status}")
            content_type = resp.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type not in {"application/zip", "application/x-zip-compressed", "application/octet-stream"}:
                raise HistDataError("unexpected HTTP content type")
            expected_length = _content_length(resp.headers)
            _storage_target(target, root)
            fd, tmp = tempfile.mkstemp(prefix=".histdata-", suffix=".part", dir=target.parent)
            digest = hashlib.sha256()
            count = 0
            with os.fdopen(fd, "wb") as out:
                try:
                    while block := resp.read(BLOCK_SIZE):
                        count += len(block)
                        if expected_length is not None and count > expected_length:
                            raise HistDataError("HTTP Content-Length mismatch")
                        out.write(block)
                        digest.update(block)
                except http.client.IncompleteRead as exc:
                    raise HistDataError("truncated HTTP response") from exc
                if expected_length is not None and count != expected_length:
                    raise HistDataError("HTTP Content-Length mismatch")
                out.flush()
                os.fsync(out.fileno())
        with open(tmp, "rb") as stream:
            if stream.read(4) != b"PK\x03\x04":
                raise HistDataError("HTTP body is not a ZIP archive")
        ticks, meta = parse_archive(tmp, expected_source_month=month)
        for _ in ticks:
            pass
        if meta["archive_sha256"] != digest.hexdigest() or meta["byte_count"] != count:
            raise HistDataError("download/archive snapshot mismatch")
        # Stage a fresh copy and verify it against the validated snapshot.
        # A replacement of the download path during validation must not be published.
        _storage_target(target, root)
        fd, publish_tmp = tempfile.mkstemp(prefix=".histdata-", suffix=".part", dir=target.parent)
        published_hash = hashlib.sha256()
        published_size = 0
        with os.fdopen(fd, "wb") as out, open(tmp, "rb") as source_file:
            while block := source_file.read(BLOCK_SIZE):
                out.write(block)
                published_hash.update(block)
                published_size += len(block)
            out.flush()
            os.fsync(out.fileno())
        if published_hash.hexdigest() != meta["archive_sha256"] or published_size != meta["byte_count"]:
            raise HistDataError("download changed before publication")
        _storage_target(target, root)
        try:
            os.link(publish_tmp, target)
        except FileExistsError as exc:
            raise HistDataError("destination appeared during download") from exc
        return {**provenance, "authority_refs": refs, "http_status": 200, "content_type": content_type,
                "byte_count": count, "archive_sha256": digest.hexdigest(), **meta}
    finally:
        for temporary in (publish_tmp, tmp):
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)


def _retrieval_utc(value: str) -> str:
    if not isinstance(value, str):
        raise HistDataError("retrieved_utc must be an explicit UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value)
        offset = parsed.utcoffset()
        if offset is None or offset.total_seconds() != 0:
            raise ValueError
    except ValueError as exc:
        raise HistDataError("retrieved_utc must be an explicit UTC timestamp") from exc
    return value


def _manifest_dict(value: ArchiveManifest | dict) -> dict:
    if isinstance(value, ArchiveManifest):
        return asdict(value)
    if not isinstance(value, dict):
        raise HistDataError("manifest must be a mapping or ArchiveManifest")
    return value


def validate_resume(previous: ArchiveManifest | dict, current: ArchiveManifest | dict) -> None:
    previous, current = _manifest_dict(previous), _manifest_dict(current)
    # Build the current manifest from the on-disk archive before calling this function.
    immutable = ("source_url", "final_url", "redirect_urls", "authority_refs", "http_status",
                 "content_type", "archive_sha256",
                 "byte_count", "csv_member", "csv_sha256", "csv_uncompressed_bytes", "status_member",
                 "status_sha256", "status_uncompressed_bytes", "parser_version", "schema_version", "source_month", "row_count",
                 "first_raw_timestamp", "last_raw_timestamp", "invalid_rows", "duplicate_rows", "out_of_order_rows")
    for record in (previous, current):
        missing = [k for k in immutable if k not in record or record[k] is None or record[k] == ""]
        if missing:
            raise HistDataError("resume conflict: " + ", ".join(missing))
        if record["parser_version"] != PARSER_VERSION or record["schema_version"] != SCHEMA_VERSION:
            raise HistDataError("resume conflict: parser_version or schema_version")
        _retrieval_utc(record.get("retrieved_utc"))
        _month(record["source_month"])
        if (record["http_status"] != 200 or not isinstance(record["content_type"], str)
                or record["content_type"] not in {
                    "application/zip", "application/x-zip-compressed", "application/octet-stream"
                }):
            raise HistDataError("resume conflict: HTTP provenance")
        _provenance(record)
        _authority_refs(record["authority_refs"])
        for key in ("archive_sha256", "csv_sha256", "status_sha256"):
            if not isinstance(record[key], str) or not re.fullmatch(r"[0-9a-f]{64}", record[key]):
                raise HistDataError("resume conflict: " + key)
        for key in ("byte_count", "csv_uncompressed_bytes", "row_count"):
            if type(record[key]) is not int or record[key] <= 0:
                raise HistDataError("resume conflict: " + key)
        if type(record["status_uncompressed_bytes"]) is not int or record["status_uncompressed_bytes"] < 0:
            raise HistDataError("resume conflict: status_uncompressed_bytes")
        for key in ("invalid_rows", "duplicate_rows", "out_of_order_rows"):
            if type(record[key]) is not int or record[key] != 0:
                raise HistDataError("resume conflict: " + key)
    def comparable(record, key):
        if key == "authority_refs":
            return _authority_refs(record[key])
        if key == "redirect_urls":
            return tuple(record[key])
        return record[key]
    differences = [k for k in immutable if comparable(previous, k) != comparable(current, k)]
    if differences:
        raise HistDataError("resume conflict: " + ", ".join(differences))


def build_manifest(path: str | Path, download: dict, retrieved_utc: str, *,
                   expected_source_month: str) -> ArchiveManifest:
    month = _month(expected_source_month)
    _retrieval_utc(retrieved_utc)
    source, final, chain = _provenance(download)
    refs = _authority_refs(download.get("authority_refs"))
    if download.get("source_month") != month:
        raise HistDataError("download source_month mismatch")
    path = Path(path)
    ticks, meta = parse_archive(path, expected_source_month=month)
    count = 0
    first = last = None
    for tick in ticks:
        count += 1
        if first is None:
            first = tick.source_timestamp_text
        last = tick.source_timestamp_text
    digest = meta["archive_sha256"]
    if digest != download.get("archive_sha256") or meta["byte_count"] != download.get("byte_count"):
        raise HistDataError("download/archive hash or byte-count mismatch")
    for key in ("csv_member", "csv_sha256", "csv_uncompressed_bytes", "status_member",
                "status_uncompressed_bytes", "status_sha256"):
        if download.get(key) != meta[key]:
            raise HistDataError("download/archive member mismatch: " + key)
    if (download.get("http_status") != 200 or not isinstance(download.get("content_type"), str)
            or download["content_type"] not in {
                "application/zip", "application/x-zip-compressed", "application/octet-stream"
            }):
        raise HistDataError("invalid HTTP provenance")
    return ArchiveManifest(source, final, chain, refs, retrieved_utc, 200, download["content_type"],
                           meta["byte_count"], digest, meta["csv_member"], meta["csv_sha256"],
                           meta["csv_uncompressed_bytes"], meta["status_member"],
                           meta["status_uncompressed_bytes"], meta["status_sha256"],
                           PARSER_VERSION, SCHEMA_VERSION, month, count, first, last, 0, 0, 0)


def write_manifest(manifest: ArchiveManifest, path: str | Path, *, external_storage_root: str | Path) -> None:
    root, target = _storage_target(path, external_storage_root, ".json")
    if target.exists():
        raise HistDataError("destination already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    _storage_target(target, root, ".json")
    fd, tmp = tempfile.mkstemp(prefix=".histdata-", suffix=".part", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(asdict(manifest), indent=2, sort_keys=True) + "\n")
            out.flush()
            os.fsync(out.fileno())
        _storage_target(target, root, ".json")
        try:
            os.link(tmp, target)
        except FileExistsError as exc:
            raise HistDataError("destination appeared during write") from exc
    finally:
        os.unlink(tmp)
