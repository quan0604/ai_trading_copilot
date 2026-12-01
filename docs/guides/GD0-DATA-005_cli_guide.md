# GD0-DATA-005 — huong dan parser, inventory va Feed Inspector

Tai lieu nay mo ta cac lenh xu ly local. Tat ca file CSV/JSON tu TradingView, MT5, Feed Inspector va raw tick phai nam trong `data/` hoac thu muc local do PO chon; khong dua du lieu that vao Git/public report.

## 1. Parity parser voi TradingView CSV

`tools/parity.py --pine-log` tiep nhan ca log AUDIT2 dang text cu va TradingView CSV co hai cot `Date`/`Message`, `Day`/`Message`, `Ngày`/`Tin nhắn`. CSV UTF-8 BOM va quoted field co comma, quote, newline duoc doc theo CSV. Cot Date/Day duoc kiem schema nhung khong duoc dung lam timestamp tin hieu; key va huong van lay tu AUDIT2. `CONFIG_ID` chi doc tu META/POSITION AUDIT2, khong suy tu ten file.

```powershell
python tools\parity.py `
  --config-id V31-B-20261130 `
  --pine-log data\pine-logs.csv `
  --ea-dir data\mt5 `
  --from 2026-11-01T17:00:00Z `
  --to 2026-11-27T17:00:00Z `
  --out-dir reports
```

Neu gap `AUDIT2,DIAG`, parser tach rieng va bao `UNVERIFIED`; contract DIAG chua duoc phe duyet nen payload khong duoc parse/doi chieu. AUDIT2 kind chua biet cung duoc bao ro `UNVERIFIED`, khong bi bo qua.

## 2. Spread verification va gia SL/TP

- EA BAR spread duong chi tao **diagnostic tolerance provisional**. Bao cao ghi ro source va van `UNVERIFIED`; khong duoc xem `WITHIN_TOL` diagnostic la price parity PASS.
- Median bang 0, khong co sample, unit sai, hoac sample invalid khong tao tolerance formal. Spread am/invalid lam du lieu invalid.
- Quote CSV doc lap chi bo sung structural evidence cho diagnostic tolerance; utility nay khong the xac thuc provenance hay coverage va khong danh dau tolerance formal. Operator attestation khong thay the hai bang chung do. File mau co the duoc truyen de hien thi median provisional va status rieng:

```powershell
python tools\parity.py `
  --config-id V31-B-20261130 `
  --pine-log data\pine-logs.csv `
  --ea-dir data\mt5 `
  --from 2026-11-01T17:00:00Z `
  --to 2026-11-27T17:00:00Z `
  --spread-evidence-csv data\independent-quotes.csv `
  --spread-evidence-source "ten feed va ma export do PO xac nhan" `
  --spread-evidence-independent `
  --out-dir reports
```

CSV spread evidence can dung header `timestamp_utc_ms,bid,ask`; timestamp la UTC epoch milliseconds, quote phai huu han va duong, ask >= bid. Parser validate tat ca dong, loc `[from,to)` va tinh median exact khi toi da 200,000 mau; vuot nguong dung deterministic Algorithm-R reservoir capacity 200,000, chi la uoc tinh diagnostic. Report tach structural validation, provenance operator-declared (khong authenticated) va coverage (khong duoc chung minh boi count/span). Tool khong co co che provenance/coverage approval, do do moi tolerance deu `PROVISIONAL_UNVERIFIED`. Khong truyen Feed Inspector median tu dong; khong co fallback 100 points hay 0.1 USD. Absolute price differences van duoc tinh khi tolerance UNVERIFIED. Bao cao parity khong tuyen bo Gate PASS.

## 3. Tick inventory streaming

Utility doc CSV tuan tu, khong doc ca file vao RAM. PO phai khai bao ten cot va timezone; timestamp naive duoc gan timezone khai bao, timestamp DST ambiguous/nonexistent bi dem invalid. Timestamp epoch can `--epoch-unit`. `--gap-threshold-seconds` la nguong inventory do nguoi chay chon ro rang, khong phai nguong tu dong suy ra mat du lieu.

```powershell
$RAW_TIMEZONE = "<PO-confirmed-IANA-timezone>" # Set only after PO confirms the source timezone.
$RAW_GAP_THRESHOLD_SECONDS = "<PO-selected-seconds>"
python tools\tick_inventory.py `
  --input data\raw-ticks.csv `
  --timestamp-column timestamp `
  --bid-column bid `
  --ask-column ask `
  --timezone $RAW_TIMEZONE `
  --audit-from 2026-11-01T17:00:00Z `
  --audit-to 2026-11-27T17:00:00Z `
  --gap-threshold-seconds $RAW_GAP_THRESHOLD_SECONDS `
  --chunk-records 100000 `
  --reservoir-size 200000 `
  --temp-dir D:\Temp `
  --daily-output-csv reports\V31-B-20261130_tick_days.csv `
  --out reports\V31-B-20261130_tick_inventory.json
```

`--temp-dir` phai ton tai va du cho sort scratch. Neu timestamp la numeric epoch, chi them `--epoch-unit s|ms|us|ns` sau khi PO xac nhan unit; neu ISO text thi bo option nay. Input duoc doc tung dong; raw file chi mo read-only. Exact duplicate dung external sort run 24 byte/key (`timestamp_ns,bid,ask`) va fan-in 64, gom run online; danh sach run duoc giu O(64 * so tang merge), khong O(so tick). Trong merge, input va output run co the cung ton tai, nen scratch disk peak co the gan 48 bytes cho moi quote hop le, cong overhead filesystem/SQLite. Khong chay neu dung luong dia tam khong du. Timestamp ordering va gap detection O(1) state theo tung dong; chi toi da 100 gap sample duoc giu.

Daily aggregation dung SQLite temp table co page cache 2 MiB, buffer RAM toi da 2,048 ngay va report JSON chi giu toi da 10,000 day buckets. Neu nhieu hon, JSON ghi `tick_count_by_day: null`; dung `--daily-output-csv reports\<CONFIG_ID>_tick_days.csv` de stream day-by-day count day du. So distinct local days va trang thai detail duoc ghi trong JSON.

`--out` va `--daily-output-csv` duoc kiem tra truoc khi doc input: khong duoc trung raw tick, market-closure CSV, nhau qua relative/absolute path, symlink, hardlink (va case-insensitive tren Windows), hoac file output da ton tai. Loi collision tra exit code 2 va khong tao/ghi output.

JSON tach `full_period_spread_stats` va `audit_window_spread_stats`. Moi phan co total/valid/invalid quote counts, so spread duong/0/am va quantiles. Quality quantiles bao gom ca spread 0 va am; `spread_evidence_eligible` la thong ke rieng chi gom spread duong, nhung khong chung minh provenance, coverage hay formal verification. Reservoir Algorithm-R cua moi nhom co capacity rieng; tong quantile memory toi da la 4 x `--reservoir-size` gia tri. Neu vuot reservoir, report ghi sample size, phuong phap va uoc tinh rank error DKW-style 95% (`sqrt(ln(40)/(2k))`); day la sai so rank, khong phai sai so theo don vi gia.

Gap chi la khoang thoi gian giua timestamp lien tiep; tool khong goi gap la mat du lieu. Neu PO co lich dong cua da xac nhan, truyen CSV `start_utc_ms,end_utc_ms,description`; gap nam tron trong lich moi duoc gan `DECLARED_MARKET_CLOSURE`, giao cat mot phan van con phan UNVERIFIED. Khong co lich thi gap la UNVERIFIED.

JSON co `audit_tick_count` neu co audit window, nhung inventory count khong chung minh export completeness hay broker session coverage.

## 4. Lenh chay khi PO cung cap duong dan du lieu

Khong tu tim hoac tu chon du lieu. PO/Agent dien duong dan sau khi PO cap quyen su dung. Pham vi audit phai la UTC va duoc Leader/PO chi dinh.

```powershell
$FROM_UTC = "2026-11-01T17:00:00Z"
$TO_UTC = "2026-11-27T17:00:00Z"
$PINE_A = "data\PO-provided\A\pine-logs.csv"
$EA_A = "data\PO-provided\A\ea-csv"
$PINE_B = "data\PO-provided\B\pine-logs.csv"
$EA_B = "data\PO-provided\B\ea-csv"

python tools\parity.py --config-id V31-A-20261127 --pine-log $PINE_A --ea-dir $EA_A --from $FROM_UTC --to $TO_UTC --out-dir reports
python tools\parity.py --config-id V31-B-20261130 --pine-log $PINE_B --ea-dir $EA_B --from $FROM_UTC --to $TO_UTC --out-dir reports
```

TradingView schema: `Date,Message`, `Day,Message` hoac `Ngày,Tin nhắn`; ho tro UTF-8 BOM va quoted CSV. Date/Day la cot schema, khong phai signal timestamp. Timestamp signal duoc doc tu AUDIT2 payload (UTC epoch milliseconds). CONFIG_ID phai co trong META/POSITION payload; ten file khong duoc dung thay the. EA folder can CSV audit exports theo schema hien hanh; `signal_close_utc_ms` va `bar_close_utc_ms` la UTC epoch milliseconds, RUN_ID/CONFIG_ID phai khop noi dung va lenh. Outputs la Markdown/CSV trong `reports/` theo CONFIG_ID.

Feed Inspector M5 voi EA BAR tham chieu:

```powershell
$FEED_M5 = "data\PO-provided\feed-inspector-M5.csv"
$EA_BAR = "data\PO-provided\B\ea-csv\<CONFIG_ID>_<RUN_ID>_BAR.csv"
python tools\feed_inspector.py --m5-csv $FEED_M5 --reference-ea-bar $EA_BAR --audit-from $FROM_UTC --audit-to $TO_UTC --out reports\V31-B-YYYYMMDD_feed_inspector.json
```

Feed Inspector schema la 13 cot o muc adapter ben duoi. Contract MQL5 ghi bar thuong voi `record_type=BAR`, UTC co dang `YYYY.MM.DD HH:MM:SSZ`, dong truy van loi la `QUERY_ERROR`, va dong bo qua la `RUN_STATUS`; adapter cung nhan `M5` nhu alias tu fixture/format cu. `DST_AMBIGUOUS` co the nam trong cot UTC cua mot dong BAR va duoc bao rieng, khong parse thanh timestamp. Join chinh xac theo milliseconds UTC cua bar close; khong suy timezone tu cot server va khong fuzzy-shift. Record type khong nhan dang duoc bao `UNKNOWN_RECORD_TYPE`. Neu reference la TradingView M5 thay EA BAR, phai khai bao cot thoi gian va timezone/offset neu timestamp khong co offset.

Raw tick CSV khoang 9 GB: chay local, khong upload. PO phai xac nhan ten cot, timestamp la ISO hay epoch, epoch unit neu co, timezone IANA cho timestamp naive/day buckets, audit window, gap threshold va temp disk du truoc khi chay. Khong co gia tri mac dinh cho timezone. Khi timestamp la numeric epoch, them `--epoch-unit` voi unit PO xac nhan; khi ISO, bo flag nay. Dien bien duoi day theo bang PO xac nhan:

```powershell
$RAW_TICKS = "data\PO-provided\raw-ticks.csv"
$RAW_TIME_COLUMN = "<PO-confirmed timestamp column>"
$RAW_BID_COLUMN = "<PO-confirmed bid column>"
$RAW_ASK_COLUMN = "<PO-confirmed ask column>"
$RAW_TIMEZONE = "<PO-confirmed IANA timezone>"
$RAW_EPOCH_UNIT = "<s|ms|us|ns; only when timestamp is numeric epoch>"
$RAW_GAP_THRESHOLD_SECONDS = "<PO-selected-seconds>"
python tools\tick_inventory.py --input $RAW_TICKS --timestamp-column $RAW_TIME_COLUMN --bid-column $RAW_BID_COLUMN --ask-column $RAW_ASK_COLUMN --timezone $RAW_TIMEZONE --epoch-unit $RAW_EPOCH_UNIT --audit-from $FROM_UTC --audit-to $TO_UTC --gap-threshold-seconds $RAW_GAP_THRESHOLD_SECONDS --chunk-records 100000 --reservoir-size 200000 --temp-dir D:\Temp --daily-output-csv reports\V31-B-20261130_tick_days.csv --out reports\V31-B-20261130_tick_inventory.json
```

Neu raw timestamp la ISO thay vi numeric epoch, xoa `--epoch-unit $RAW_EPOCH_UNIT`; neu timezone/format chua duoc xac nhan thi chua chay. JSON va daily CSV la output local, raw file chi doc; khong can upload raw tick.

## 5. Feed Inspector M5 adapter

Adapter yeu cau dung schema/order cot:

`record_type,bar_open_server,bar_open_utc,bar_close_server,bar_close_utc,open,high,low,close,tick_volume,real_volume,spread_points,note`

Cot `_utc` duoc doc truc tiep; format thuc te `YYYY.MM.DD HH:MM:SSZ` va ISO UTC `Z`/`+00:00` duoc ho tro. Adapter khong doi timezone hay suy timestamp tu cot server. Type `BAR` duoc dung lam bar, `QUERY_ERROR` va `RUN_STATUS` duoc giu thanh status, `DST_AMBIGUOUS` trong cot UTC duoc bao rieng va bo qua khoi join. `M5` duoc nhan nhu alias cu. Record type la duoc bao `UNKNOWN_RECORD_TYPE`; sai so cot/note, duplicate close key va OHLC invalid cung duoc ghi ro. Duplicate key khong duoc ghep vao doi chieu.

Report co `bar_record_count`, `parsed_bar_record_count` va `record_type_counts` de tach so dong BAR doc duoc khoi so bar parse duoc. Kiem tra lai exact OHLC sau exact UTC join; `exact_timestamp_matches` khong tu dong co nghia OHLC match.

So sanh voi file EA BAR:

```powershell
python tools\feed_inspector.py `
  --m5-csv data\feed-inspector-M5.csv `
  --reference-ea-bar $EA_BAR `
  --audit-from 2026-11-01T17:00:00Z `
  --audit-to 2026-11-27T17:00:00Z `
  --warmup-from 2026-10-27T14:00:00Z `
  --warmup-to 2026-11-01T17:00:00Z `
  --out reports\V31-B-20261130_feed_inspector.json
```

Hoac thay `--reference-ea-bar` bang `--reference-tv-csv data\tv-m5.csv`. Neu TradingView time naive, khai bao `--tv-timezone` hoac `--tv-utc-offset`; adapter khong tu doi timezone. Warmup la `[warmup-from,warmup-to)`, bat buoc ket thuc dung `audit-from`; audit la `[audit-from,audit-to)`. Join chi exact theo UTC bar close. Timestamp chi co o ca hai feed moi duoc so OHLC; missing/extra bars la coverage difference chua phan loai, khong bi ket luan nham thanh feed-price difference. Khi chua co session/closure calendar duoc phe duyet, adapter ghi `market_session_coverage=NOT_EVALUATED`; timestamp khong co o ca hai nguon khong the phan biet market closure voi export thieu.

## 6. Gate evidence va file local con thieu

Parity Markdown giu Precision, Recall, Jaccard, Matched, TV-only, EA-only, absolute price differences, spread source/status, warmup, state synchronization, export completeness va tick inventory count neu duoc cung cap. Jaccard 90% van la de xuat Leader, chua co PO approval. Bao cao luon ghi `Gate 0: NOT CLAIMED`.

GD0-DATA-005 khong dong goi raw tick, Feed Inspector export that, hay trading report. Khi PO/Agent duoc cap quyen va co duong dan, schema, timestamp unit va timezone, dung cac lenh o muc 4; raw tick chay local va khong upload. Timestamp raw khong tu duoc gan timezone. M02 nam ngoai R2 va can task/evidence rieng; DIAG contract chua duoc phe duyet.
