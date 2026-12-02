# GD0-DATA-005-R2 — regression report

**Ngay:** 2026-12-01 (Asia/Ho_Chi_Minh)  
**Workspace:** `gd0-data-005`  
**Branch / base:** `claude/gd0-data-005` / `d0b3019ce9e57817ee072aa5bf141637b1cd8e50`  
**Du lieu:** synthetic fixtures only; khong co raw PO data trong report nay.

## Ket qua regression

| Giai doan | Lenh | Ket qua |
|---|---|---|
| Truoc thay doi, tren approved base | `python -m unittest discover -s tests -v` | 57/57 PASS; exit code 0 |
| Sau R2 defect remediation | `python -m unittest discover -s tests -v` | 79/79 PASS; exit code 0; inherited 73 R1 tests plus 6 R2 tests. |
| Synthetic parity report | `python tools/parity.py --config-id V31-A-20261127 --pine-log tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt --ea-dir tests/fixtures/synthetic/ea_csv_SYNTHETIC --from 1793699700000 --to 1793705400000 --evidence tests/fixtures/synthetic/evidence_SYNTHETIC.csv --synthetic --out-dir reports/summary` | TV=5, EA=5, MATCHED=3, TV_ONLY=1, EA_ONLY=1, WRONG_DIRECTION=1, INVALID=0; ket luan `UNVERIFIED`, Gate 0 khong duoc tuyen bo PASS |

Fixture/report trong bang tren chi la gia tri gia lap de kiem tra parser va bao cao. No khong phai TradingView/MT5 output hoac bang chung parity thuc.

## Bang chung real-data do Tech Lead cung cap tu R1

Tech Lead bao da kiem ZIP SHA-256, manifest 49/49, regression 73/73, baseline hashes va kha nang doc TradingView CSV A/B; numerical trading evidence khong sao chep vao review bundle. Spread verification=`UNVERIFIED`. R2 khong doc lai cac file thuc; parity source khong doi. Jaccard 90% chua du PO approval.

## Bao phu GD0-DATA-005

| Hang muc | Ket qua kiem tra |
|---|---|
| TradingView CSV | PASS synthetic: Vietnamese/English header, UTF-8 BOM, quoting, comma, quote, newline trong Message; timestamp ORDER lay tu AUDIT2, khong lay cot Date; schema sai duoc bao ro. |
| AUDIT2 diagnostic/unknown | PASS synthetic: DIAG duoc giu rieng va UNVERIFIED; kind chua biet duoc bao, khong bi bo qua; khong ap dat schema DIAG. |
| Spread tolerance | PASS synthetic: zero/absent/invalid khong tao verified tolerance. External samples chi structural; operator attestation khong xac thuc provenance/coverage. Structural validation, provenance, coverage duoc tach rieng; abs price diff luon co. Moi tolerance van provisional/unverified. |
| Tick inventory | PASS synthetic stress: CSV stream; exact duplicate external sort theo key 24 byte, online fan-in 64; timestamp order/gaps O(1); SQLite day aggregation bounded; 4 Algorithm-R reservoirs bounded; full/audit quality va positive-only eligible stats tach rieng. Khong chay raw tick real. |
| Feed Inspector | PASS synthetic: real MQL5 contract o approved HEAD doc read-only; `BAR`, dot-date UTC `Z`, exact UTC-close join; `DST_AMBIGUOUS` field, `QUERY_ERROR`, `RUN_STATUS`, unknown type, duplicates, OHLC/note/coverage duoc bao. Khong co real export duoc tai kiem trong R2. |
| Gate reporting | PASS synthetic: Precision, Recall, Jaccard, Matched, TV-only, EA-only, absolute price differences, spread, warmup, state synchronization, export completeness va tick coverage cung xuat hien; `Gate 0: NOT CLAIMED`. |
| Frozen files | PASS: 3 hash trong `baseline/SHA256SUMS.txt` khop; khong sua Pine, EA, preset hay manifest. |

## R2 defect regression

| Defect | Synthetic verification |
|---|---|
| D005-F01 output collision | JSON output trùng raw input; daily output trùng market-closure input; JSON/daily trùng nhau; existing output; relative/absolute alias; hardlink/symlink; Windows case-insensitive alias. Mọi lệnh lỗi trả 2; SHA-256 input giữ nguyên; collision preflight chạy trước đọc/processing. |
| D005-F02 audit spread | Synthetic 01/11=1.0, 02/11=0.1, 03/11=2.0; full median=1.0; cửa sổ chỉ 02/11 cho median=0.1 và 1 sample. Zero/am nằm trong quality population; positive-only evidence-eligible quantiles là nhóm riêng và không tạo formal PASS. |
| D005-F03 Feed Inspector | Synthetic 13-column schema y hệt source MQL5, rows `BAR` và timestamps `YYYY.MM.DD HH:MM:SSZ`, DST marker trong cột UTC, QUERY_ERROR, RUN_STATUS, unknown type, quoted note và duplicate. Exact timestamp/OHLC comparison được kiểm bằng regression; actual real-data counts chưa rerun. |

## Source contract and fixture line endings

- MQL5 source được đọc tại `41c40a9787f0d5e35508fefeddba912e09813587:src/mql5/scripts/GD0_Feed_Inspector.mq5`; không sửa MQL5. Header thực tế là 13 cột; normal bar là `BAR`; UTC `Stamp(...)+Z`; query lỗi là `QUERY_ERROR`; ambiguous DST đặt literal `DST_AMBIGUOUS` trong UTC field; skip status là `RUN_STATUS`.
- Bốn CSV tổng hợp được kiểm byte-level: Pine VI=27 CRLF, Pine EN=27 CRLF, Feed Inspector=8 CRLF, tick=9 CRLF; tất cả có 0 bare LF và 0 bare CR (newline trong quoted TradingView Message cũng CRLF). SHA-256 nằm trong bundle manifest.
- Review ZIP R2: `C:\AI Trading Copilot-review\GD0-DATA-005_R2_final_review_bundle_20261201.zip`; SHA-256 ZIP có trong companion `.sha256`.

## Frozen SHA-256

| File | SHA-256 da kiem |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |

## Gioi han kiem thu

- Khong dua GD0-DATA-004 report, Feed Inspector export that hay raw tick export vao review bundle.
- Raw tick path, cot/schema thuc va timezone export chua duoc PO xac nhan; real-data inventory/qualification chua chay.
- M02 separation reconstruction ngoai pham vi R2 va van UNVERIFIED; khong co ket luan nguyen nhan goc.
- Source spread trong CSV bo sung la operator-attested; tool kiem schema, gia va window nhung khong the xac thuc nguon goc file.
- Spread evidence va timestamp span khong chung minh export completeness/session coverage; structural PASS khong duoc coi la formal tolerance.
- Tick quantiles exact neu n <= k; neu n > k dung deterministic Algorithm-R reservoir, linear interpolation q*(n-1), DKW-style 95% rank-error estimate `sqrt(ln(40)/(2k))`; khong co bound sai so theo don vi gia. Exact duplicate scratch dung 24 bytes/key va peak merge overlap uoc tinh gan 48 bytes/valid quote, tru filesystem overhead/SQLite DB. RAM state: chunk-record limit, max 2,048 buffered day keys, 2 MiB SQLite cache, reservoir capacity, toi da 100 gap samples va toi da 10,000 JSON day detail; day detail nhieu hon co the stream CSV.
- Spread quantiles dung bon reservoir capacity k: full-period quality, audit quality, full-period positive-only eligible, audit positive-only eligible; memory la O(4k), khong tang theo so tick. Median/percentiles cua quality populations khong bo am/zero; eligible subset khong co y nghia formal verification.
- Jaccard 90% van la de xuat Leader, chua co PO approval. Bao cao synthetic khong danh gia Gate 0.
