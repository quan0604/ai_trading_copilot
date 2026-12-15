"""Safe, streaming reader for HistData Generic ASCII ZIP archives."""
from __future__ import annotations
import hashlib, json, re, urllib.request, zipfile
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Iterator

class HistDataError(ValueError): pass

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
    retrieved_utc: str
    http_status: int
    content_type: str
    byte_count: int
    archive_sha256: str
    csv_member: str
    csv_uncompressed_bytes: int
    status_member: str | None
    status_sha256: str | None
    parser_version: str
    row_count: int
    first_raw_timestamp: str | None
    last_raw_timestamp: str | None
    duplicate_rows: int
    out_of_order_rows: int


def _safe_member(name: str) -> bool:
    p = PurePosixPath(name)
    return not p.is_absolute() and ".." not in p.parts and "\\" not in name and not re.match(r"^[A-Za-z]:", name)

def _decimal(value: str, label: str, row: int) -> Decimal:
    try: d = Decimal(value)
    except InvalidOperation as e: raise HistDataError(f"row {row}: invalid {label}") from e
    if not d.is_finite(): raise HistDataError(f"row {row}: non-finite {label}")
    return d

def _iter_csv(stream: BinaryIO, member: str) -> Iterator[Tick]:
    previous = None; seen = set()
    for seq, raw in enumerate(stream, 1):
        try: line = raw.decode("ascii").strip()
        except UnicodeDecodeError as e: raise HistDataError(f"row {seq}: non-ASCII data") from e
        if not line: continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 4: raise HistDataError(f"row {seq}: expected four fields")
        ts, bs, asks, vs = parts
        try: datetime.strptime(ts, "%Y.%m.%d %H:%M:%S.%f")
        except ValueError as e: raise HistDataError(f"row {seq}: invalid source timestamp") from e
        bid, ask, vol = (_decimal(bs,"Bid",seq), _decimal(asks,"Ask",seq), _decimal(vs,"Volume",seq))
        if bid <= 0 or ask <= 0 or ask < bid: raise HistDataError(f"row {seq}: invalid Bid/Ask")
        # Preserve each physical line's 1-based sequence, including blank-line gaps.
        key = (ts, bs, asks, vs)
        if key in seen: raise HistDataError(f"row {seq}: duplicate tick")
        seen.add(key)
        if previous is not None and ts < previous: raise HistDataError(f"row {seq}: out-of-order timestamp")
        previous = ts
        yield Tick(ts, seq, bid, ask, vol, member)

def parse_archive(path: str | Path) -> tuple[Iterator[Tick], dict]:
    """Validate ZIP before returning lazy tick iterator and member metadata."""
    path = Path(path)
    try:
        zf = zipfile.ZipFile(path)
        bad = zf.testzip()
        if bad: raise HistDataError(f"ZIP CRC failure: {bad}")
        infos = zf.infolist()
        if not infos or any(not _safe_member(i.filename) for i in infos): raise HistDataError("unsafe ZIP member path")
        csvs = [i for i in infos if i.filename.lower().endswith(".csv")]
        statuses = [i for i in infos if i.filename.lower().endswith(".txt")]
        if len(csvs) != 1 or len(statuses) > 1: raise HistDataError("expected one CSV and at most one status TXT")
        ci = csvs[0]
        if not re.fullmatch(r"DAT_ASCII_XAUUSD_T_\d{6}\.csv", PurePosixPath(ci.filename).name, re.I): raise HistDataError("unexpected HistData CSV member name")
        def iterator():
            with zipfile.ZipFile(path) as z, z.open(ci, "r") as stream:
                yield from _iter_csv(stream, ci.filename)
        meta = {"csv_member":ci.filename,"csv_uncompressed_bytes":ci.file_size,
                "status_member":statuses[0].filename if statuses else None,
                "status_sha256":hashlib.sha256(zf.read(statuses[0])).hexdigest() if statuses else None}
        return iterator(), meta
    except zipfile.BadZipFile as e: raise HistDataError("invalid ZIP archive") from e

def download_archive(url: str, destination: str | Path, *, timeout: float = 60) -> dict:
    """Download a URL obtained through HistData's free browser flow; persist only ZIP bytes."""
    if not url.lower().startswith("https://www.histdata.com/"): raise HistDataError("download URL must use HistData HTTPS host")
    path=Path(destination); path.parent.mkdir(parents=True, exist_ok=True)
    req=urllib.request.Request(url, headers={"User-Agent":"EXP-010 research adapter"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp, path.open("wb") as out:
            h=hashlib.sha256(); count=0
            while True:
                block=resp.read(1024*1024)
                if not block: break
                out.write(block); h.update(block); count += len(block)
            return {"source_url":url,"http_status":resp.status,"content_type":resp.headers.get("Content-Type",""),"byte_count":count,"archive_sha256":h.hexdigest()}
    except Exception:
        path.unlink(missing_ok=True); raise

def validate_resume(previous: dict, current: dict) -> None:
    """Resume only when immutable source, schema and authority inputs agree."""
    fields=("archive_sha256","parser_version","schema_version","authority_refs")
    differences=[k for k in fields if previous.get(k)!=current.get(k)]
    if differences: raise HistDataError("resume conflict: "+", ".join(differences))

def build_manifest(path: str | Path, download: dict, retrieved_utc: str) -> ArchiveManifest:
    """Consume the stream once and assemble auditable archive and row provenance."""
    path=Path(path)
    rows, meta=parse_archive(path)
    count=0; first=last=None
    for row in rows:
        count += 1
        if first is None: first=row.source_timestamp_text
        last=row.source_timestamp_text
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): digest.update(block)
    return ArchiveManifest(download['source_url'],retrieved_utc,int(download['http_status']),download['content_type'],
        path.stat().st_size,digest.hexdigest(),meta['csv_member'],meta['csv_uncompressed_bytes'],meta['status_member'],
        meta['status_sha256'],'1.0.0',count,first,last,0,0)

def write_manifest(manifest: ArchiveManifest, path: str | Path) -> None:
    Path(path).write_text(json.dumps(asdict(manifest),indent=2,sort_keys=True)+'\n',encoding='utf-8')
