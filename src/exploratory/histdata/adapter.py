"""Safe streaming HistData Generic ASCII Tick acquisition; timestamps remain raw."""
from __future__ import annotations
import hashlib, json, os, re, tempfile, urllib.parse, urllib.request, zipfile
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Iterator

PARSER_VERSION = "1.1.0"
SCHEMA_VERSION = "histdata-generic-ascii-tick-v1"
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
    source_url: str; retrieved_utc: str; http_status: int; content_type: str
    byte_count: int; archive_sha256: str; csv_member: str; csv_sha256: str
    csv_uncompressed_bytes: int; status_member: str | None; status_sha256: str | None
    parser_version: str; schema_version: str; source_month: str; row_count: int
    first_raw_timestamp: str | None; last_raw_timestamp: str | None
    invalid_rows: int; duplicate_rows: int; out_of_order_rows: int

def _safe_member(name: str) -> bool:
    p=PurePosixPath(name)
    return not p.is_absolute() and ".." not in p.parts and "\\" not in name and not re.match(r"^[A-Za-z]:",name)

def _decimal(value: str, label: str, row: int) -> Decimal:
    try: d=Decimal(value)
    except InvalidOperation as e: raise HistDataError(f"row {row}: invalid {label}") from e
    if not d.is_finite(): raise HistDataError(f"row {row}: non-finite {label}")
    return d

def _iter_csv(stream: BinaryIO, member: str) -> Iterator[Tick]:
    previous=None; previous_tick=None
    for seq,raw in enumerate(stream,1):
        try: line=raw.decode('ascii').strip()
        except UnicodeDecodeError as e: raise HistDataError(f"row {seq}: non-ASCII data") from e
        if not line: continue
        parts=[p.strip() for p in line.split(',')]
        if len(parts)!=4: raise HistDataError(f"row {seq}: expected four fields")
        ts,bs,ask_s,vol_s=parts
        if not re.fullmatch(r"\d{8} \d{9}",ts): raise HistDataError(f"row {seq}: timestamp must be YYYYMMDD HHMMSSNNN")
        try: datetime.strptime(ts[:8]+ts[9:15],"%Y%m%d%H%M%S")
        except ValueError as e: raise HistDataError(f"row {seq}: invalid source timestamp") from e
        bid,ask,vol=(_decimal(bs,'Bid',seq),_decimal(ask_s,'Ask',seq),_decimal(vol_s,'Volume',seq))
        if bid<=0 or ask<=0 or ask<bid: raise HistDataError(f"row {seq}: invalid Bid/Ask")
        key=(ts,bs,ask_s,vol_s)
        if previous is not None and ts<previous: raise HistDataError(f"row {seq}: out-of-order timestamp")
        if key==previous_tick: raise HistDataError(f"row {seq}: duplicate tick")
        previous=ts; previous_tick=key
        yield Tick(ts,seq,bid,ask,vol,member)

def parse_archive(path: str|Path) -> tuple[Iterator[Tick],dict]:
    path=Path(path)
    try:
        with zipfile.ZipFile(path) as zf:
            if zf.testzip(): raise HistDataError("ZIP CRC failure")
            infos=zf.infolist()
            if not infos or any(not _safe_member(i.filename) for i in infos): raise HistDataError("unsafe ZIP member path")
            csvs=[i for i in infos if i.filename.lower().endswith('.csv')]
            statuses=[i for i in infos if i.filename.lower().endswith('.txt')]
            if len(csvs)!=1 or len(statuses)!=1: raise HistDataError("expected exactly one CSV and one status TXT")
            ci=csvs[0]; name=PurePosixPath(ci.filename).name
            m=re.fullmatch(r"DAT_ASCII_XAUUSD_T_(\d{6})\.csv",name,re.I)
            if not m: raise HistDataError("unexpected HistData CSV member name")
            if ci.file_size == 0: raise HistDataError("empty tick archive")
            month=m.group(1)
            if not 1<=int(month[4:])<=12: raise HistDataError("invalid source month")
            status=statuses[0]
            csv_hash=hashlib.sha256(); status_hash=hashlib.sha256(zf.read(status)).hexdigest()
            with zf.open(ci) as stream:
                for block in iter(lambda:stream.read(1024*1024),b''): csv_hash.update(block)
            meta={"csv_member":ci.filename,"csv_sha256":csv_hash.hexdigest(),"csv_uncompressed_bytes":ci.file_size,
                  "status_member":status.filename,"status_sha256":status_hash,"source_month":f"{month[:4]}-{month[4:]}","quality_counters":{"invalid_rows":0,"duplicate_rows":0,"out_of_order_rows":0}}
            def iterator():
                with zipfile.ZipFile(path) as z, z.open(ci) as stream:
                    for tick in _iter_csv(stream,ci.filename):
                        if tick.source_timestamp_text[:6]!=month: raise HistDataError("tick timestamp outside archive source month")
                        yield tick
            return iterator(),meta
    except (zipfile.BadZipFile, OSError) as e: raise HistDataError("invalid or inaccessible ZIP archive") from e

def _histdata_url(url: str):
    parsed=urllib.parse.urlparse(url)
    if parsed.scheme!='https' or parsed.hostname not in {'www.histdata.com','histdata.com'}: raise HistDataError("URL must use HistData HTTPS host")

def download_archive(url: str,destination: str|Path,*,timeout:float=60,form_data:dict|None=None)->dict:
    """POST optional free-flow form fields, validate ZIP, then atomically create a new file."""
    _histdata_url(url); path=Path(destination).expanduser()
    if path.suffix.lower()!='.zip': raise HistDataError("destination must be a .zip file")
    path.parent.mkdir(parents=True,exist_ok=True)
    parent=path.parent.resolve(strict=True); target=parent/path.name
    if target.exists() or target.is_symlink(): raise HistDataError("destination already exists")
    body=urllib.parse.urlencode(form_data or {}).encode() if form_data is not None else None
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"EXP-010 research adapter","Content-Type":"application/x-www-form-urlencoded"} if body is not None else {"User-Agent":"EXP-010 research adapter"},method='POST' if body is not None else 'GET')
    tmp=None
    try:
        with urllib.request.urlopen(req,timeout=timeout) as resp:
            if resp.status!=200: raise HistDataError(f"HTTP status {resp.status}")
            content_type=resp.headers.get('Content-Type','')
            fd,tmp=tempfile.mkstemp(prefix='.histdata-',suffix='.part',dir=parent)
            h=hashlib.sha256(); count=0
            with os.fdopen(fd,'wb') as out:
                while True:
                    block=resp.read(1024*1024)
                    if not block: break
                    out.write(block); h.update(block); count+=len(block)
                out.flush(); os.fsync(out.fileno())
        if count<4 or open(tmp,'rb').read(4)[:2]!=b'PK': raise HistDataError("HTTP body is not a ZIP archive")
        ticks,meta=parse_archive(tmp)
        # Validate complete stream before publishing destination.
        for _ in ticks: pass
        if content_type and 'zip' not in content_type.lower() and 'octet-stream' not in content_type.lower(): raise HistDataError("unexpected HTTP content type")
        try: os.link(tmp,target)
        except FileExistsError as e: raise HistDataError("destination appeared during download") from e
        return {"source_url":url,"http_status":200,"content_type":content_type,"byte_count":count,"archive_sha256":h.hexdigest(),**meta}
    except Exception:
        raise
    finally:
        if tmp and os.path.exists(tmp): os.unlink(tmp)

def validate_resume(previous:dict,current:dict)->None:
    fields=("source_url","archive_sha256","csv_sha256","status_sha256","parser_version","schema_version","source_month","authority_refs")
    missing=[f for f in fields if f not in previous or f not in current or previous[f] in (None,'') or current[f] in (None,'')]
    differences=[f for f in fields if f in previous and f in current and previous[f]!=current[f]]
    if missing or differences: raise HistDataError("resume conflict: "+", ".join(dict.fromkeys(missing+differences)))

def build_manifest(path:str|Path,download:dict,retrieved_utc:str)->ArchiveManifest:
    path=Path(path); ticks,meta=parse_archive(path); count=0; first=last=None
    for tick in ticks:
        count+=1
        if first is None:first=tick.source_timestamp_text
        last=tick.source_timestamp_text
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):digest.update(block)
    sha=digest.hexdigest()
    if sha!=download.get('archive_sha256') or path.stat().st_size!=download.get('byte_count'):
        raise HistDataError("download/archive hash or byte-count mismatch")
    return ArchiveManifest(download['source_url'],retrieved_utc,int(download['http_status']),download['content_type'],path.stat().st_size,sha,meta['csv_member'],meta['csv_sha256'],meta['csv_uncompressed_bytes'],meta['status_member'],meta['status_sha256'],PARSER_VERSION,SCHEMA_VERSION,meta['source_month'],count,first,last,0,0,0)

def write_manifest(manifest:ArchiveManifest,path:str|Path)->None:
    Path(path).write_text(json.dumps(asdict(manifest),indent=2,sort_keys=True)+'\n',encoding='utf-8')
