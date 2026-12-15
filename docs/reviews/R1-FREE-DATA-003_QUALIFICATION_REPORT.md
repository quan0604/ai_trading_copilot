# R1-FREE-DATA-003 — HistData Source Qualification

**Authorization:** R1-DO-032 · **Priority:** P0

**Status:** `BLOCKED_EVIDENCE` · **Decision:** `NO-GO` for qualified/UTC-ready dataset; `GO` for bounded personal research under the provider's stated free/backtesting purpose

**Date:** 2026-12-15 (UTC) · **Repository:** `quan0604/ai_trading_copilot`

**Branch:** `research/r1-xauusd-quant-to-bot` · **Base HEAD:** `6301102765f4e2ddb10dbdf2cd85d75cd407cbc5`
**Environment:** Codex Cloud / Linux

## Kết luận

HistData có thể được dùng miễn phí cho nghiên cứu cá nhân trong phạm vi công bố của chính HistData: FAQ nói dữ liệu được chia sẻ cho trader/developer để backtest, trang tải cung cấp download miễn phí, và XAU/USD nằm trong danh sách cặp. Không tìm thấy giấy phép rõ ràng về tái phân phối, xuất bản raw data hoặc xây dựng database; các quyền đó là `UNKNOWN` và không nằm trong kết luận GO. HistData cũng tuyên bố không bảo đảm/chứng nhận dữ liệu.

Đã tải lại hai ZIP của pilot 002 vì file không còn trong session. SHA-256 trùng chính xác với hai hash trong báo cáo pilot; ZIP CRC và cấu trúc archive đạt. Đã tải thêm sáu archive tháng 3, 10, 11 của 2024–2025 để kiểm tra quanh DST; chỉ các tháng này được lấy, không tải full dataset. Raw ZIP nằm ngoài repository tại `/workspace/shared/downloads/R1-FREE-DATA-003/`.

Timezone thực tế vẫn là `UNKNOWN`. FAQ và chi tiết định dạng tuyên bố timestamp là EST cố định (UTC−5), không DST. Các khoảng nghỉ tick một giờ dịch giờ trong tháng 3 quanh DST Hoa Kỳ, nhưng mùa thu 2024 dịch sớm một tuần vào 28/10 (trùng tuần châu Âu kết thúc DST), rồi dịch ngược sau 03/11. Mẫu này không đủ để xác nhận một phép đổi thống nhất là UTC−5 hoặc `America/New_York`; status file không phải timestamp chuẩn độc lập. Không được xuất `timestamp_utc` hoặc chạy nghiên cứu phụ thuộc thời gian cho tới khi có crosswalk độc lập ở từng transition.

Giá trị XAUUSD quan sát được ở quy mô khoảng 2,1k–4,0k, tương thích với các giá vàng USD và CME Gold futures trong ngày đối chiếu. Nguồn độc lập xác nhận Gold futures được niêm yết bằng USD/troy ounce, nhưng đó là futures và không phải cùng spot feed/quote. HistData không công bố trong FAQ đơn vị trọng lượng/contract scale cụ thể cho XAU/USD. Vì vậy, `USD/troy ounce` là diễn giải có cơ sở nhưng chưa xác nhận trực tiếp; không áp dụng scale factor, và contract đánh dấu đơn vị `PROVISIONAL`. Kết quả không xác nhận đây là giá executable của broker hoặc OANDA.

**NO-GO** cho việc qualify dataset UTC-ready, full acquisition, production readiness, hoặc dùng làm input xác nhận/DEV/HOLDOUT. Giữ `BLOCKED_EVIDENCE` cho tới khi giải quyết timezone, đơn vị/scale quote và quyền sử dụng cần thiết cho mục đích dự kiến. Không chạy backtest/DEV/HOLDOUT; không sửa validator, exporter hay preregistration.

## 1. Bằng chứng quyền sử dụng

Nguồn chính của HistData:

- [Free Forex Data](https://www.histdata.com/download-free-forex-data/) — cung cấp file archive free qua browser flow; FTP/SFTP là dịch vụ riêng không dùng trong task.
- [FAQ](https://www.histdata.com/f-a-q/) — ghi mục đích chia sẻ cho trader/developer đang tìm dữ liệu để backtest; liệt kê XAU/USD; đồng thời nói free data không có warranty/certification.
- [Data Files: Detailed Specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/) — xác định thứ tự cột ASCII tick, định dạng timestamp, timezone do nhà cung cấp công bố.

Đánh giá: có bằng chứng phù hợp cho **tải miễn phí và nghiên cứu/backtest cá nhân** theo mục đích HistData tự nêu. Chưa tìm thấy điều khoản cấp phép rõ ràng cho tái phân phối, thương mại hóa, hoặc xuất bản dữ liệu/raw quote. Lưu trữ raw ngoài Git; báo cáo chỉ ghi aggregate/hash. Nếu nghiên cứu được chia sẻ rộng rãi hoặc thương mại, xin xác nhận quyền với HistData trước.

## 2. Raw ZIP và mẫu đã kiểm tra

Tải qua trang free download và POST form `/get.php`, không dùng FTP/SFTP, AWS Requester Pays hay khoản phí. Response cho các file là HTTP 200 `application/octet-stream`. Acquisition thực hiện ngày 2026-12-15 UTC. ZIP không được thêm vào repo.

### Pilot raw ZIP — tải lại và đối chiếu

| Archive | Bytes | SHA-256 raw ZIP | CRC / member check | Kết quả |
|---|---:|---|---|---|
| 2024-08 | 41,193,194 | `b8a47d911027bccd9a51ed1cdfc0241978551b9191ae52ca7d31da0df8b34ef6` | PASS; CSV 266,805,180 bytes + status | Hash khớp R1-FREE-DATA-002; pilot ghi 5,929,004 ticks, 26 ngày có row, 0 row lỗi |
| 2025-09 | 42,366,355 | `1d0114df8abfef5d93058be7458bd03f47a0ea2e36f3765a09c80a8952d83af9` | PASS; CSV 260,867,880 bytes + status | Hash khớp R1-FREE-DATA-002; pilot ghi 5,797,064 ticks, 26 ngày có row, 0 row lỗi |

### Archive thêm quanh DST

| Archive | Bytes | SHA-256 raw ZIP | CSV rows | Ngày có row | Ghi chú |
|---|---:|---|---:|---:|---|
| 2024-03 | 19,536,873 | `27719c29ee4aed7a36678a9050db035fa0330f66862a01f0cd8ccbbdc6e75457` | 2,749,880 | 25 | Chứa ngày trước/sau DST Hoa Kỳ 10/03 |
| 2024-10 | 38,662,632 | `32d92448517fa1ef292a8f14ef2be52af090c9cbae72ec10bbad240ba30343c1` | 5,595,679 | 27 | Chứa tuần trước DST Hoa Kỳ kết thúc 03/11 |
| 2024-11 | 40,901,859 | `db22c7a181eb6475dfecd36f8c8d247838c7befcb1f296d6755f6a276062fc1e` | 5,892,375 | 25 | Bắt đầu 04/11, sau ngày đổi DST Hoa Kỳ |
| 2025-03 | 38,082,021 | `31fcb24f72fc30d702694c2026a795c654af1c60348e078af8c3cdbdd224381b` | 5,435,239 | 26 | Chứa ngày trước/sau DST Hoa Kỳ 09/03 |
| 2025-10 | 69,758,517 | `9ec95dac974956eb1913d0093dd4ae958691d2df02bc6abe8429f9da38f34094` | 9,259,985 | 27 | File ngày 31/10 kết thúc ở 15:59:58, không có ngày giao dịch kế tiếp để kiểm status gap |
| 2025-11 | 50,005,692 | `477f1fce22031a87502242501bc7c70a4b4f64ef2c9ceb98e5b9d7fa6e263674` | 6,633,800 | 25 | Chứa 03/11, sau ngày đổi DST Hoa Kỳ |

Sáu archive transition có tổng 35,566,958 rows và 155 ngày lịch có row (cộng theo archive, không khử trùng lặp). Các rows đọc được đều đúng bốn trường, parse được giá dương, `Ask >= Bid`; không gặp row parse lỗi trong sáu file. Status reports ghi rõ các gap dài khoảng một giờ và các gap ngắn khác; HistData lưu ý một số gap là giờ nghỉ thị trường/low volume. Đây là coverage của sáu tháng được lấy, không đại diện độ phủ lịch sử hoàn chỉnh. Không phân loại mọi gap thành market closure.

## 3. Timezone evidence — kết quả `UNKNOWN`

Nguồn độc lập về luật giờ: [NIST DST Rules](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst). NIST nêu DST Hoa Kỳ bắt đầu Chủ nhật thứ hai tháng 3 và kết thúc Chủ nhật thứ nhất tháng 11. Theo quy tắc này: 2024 là 10/03–03/11; 2025 là 09/03–02/11. Đây là lịch timezone, không phải timestamp của HistData.

Status reports của các file HistData cho thấy các gap quanh giờ nghỉ hàng ngày:

| Kỳ | Trước/sau | Khoảng gap trong raw timestamp | Nhận xét |
|---|---|---|---|
| Spring 2024 | 07/03 và 11/03 | 07/03 `16:59:59–18:00:00`; 11/03 `15:59:59–17:00:00` | Dịch sớm một giờ sau ngày DST Hoa Kỳ 10/03 |
| Spring 2025 | 06/03 và 10/03 | 06/03 `16:59:59–18:00:00`; 10/03 `15:59:58–17:00:00` | Dịch sớm một giờ sau ngày DST Hoa Kỳ 09/03 |
| Fall 2024 | 24/10, 28/10 và 04/11 | 24/10 `16:59:58–18:00:00`; 28/10 `15:59:59–17:00:00`; 04/11 `16:59:59–18:00:00` | Thay đổi đầu tiên trùng tuần đổi giờ châu Âu 27/10; đảo lại sau DST Hoa Kỳ 03/11 |
| Fall 2025 | 23/10 cuối status có gap; 31/10 file kết thúc ở 15:59:58; 03/11 | 03/11 `16:59:59–18:00:00` | Mẫu October không đủ để định vị chính xác transition; November bắt đầu sau ngày DST Hoa Kỳ 02/11 |

Đối chiếu `EST fixed UTC−5` và `America/New_York`: chỉ cộng cố định 5 giờ vào mọi row sẽ không giải thích được mẫu giờ gap có nhiều lần đổi như trên nếu coi gap là session anchor; gán raw trực tiếp vào `America/New_York` cũng không giải thích lần dịch 28/10/2024 trước ngày Mỹ đổi DST. Gap có thể phụ thuộc giờ giao dịch/feed hoặc timezone khác; status file không chứng minh đồng hồ timestamp. Do đó **không suy ra quy tắc chuyển UTC từ gap**, dù FAQ nói EST cố định. Bằng chứng hiện có không đủ xác định timestamp của từng quote so với UTC độc lập.

Contract phải giữ `source_timestamp_text` nguyên trạng và `timestamp_utc=null` cho tới khi một nguồn độc lập có timestamp UTC/zone chuẩn cho cùng observations hoặc bộ mốc độc lập qua cả hai transition xác nhận được phép ánh xạ. Không được dùng fixed +5 hay `America/New_York` như đã xác minh.

## 4. Price scale, unit, spread và đối chiếu độc lập

HistData định dạng Generic ASCII tick là `DateTime,Bid,Ask,Volume`; các giá trong mẫu lưu 6 chữ số thập phân (đa số số 0 ở các vị trí cuối). Ví dụ giá source 2024-03-08 là 2157.665000/2158.005000; 2025-10-31 là 4005.275000/4006.035000. Không có bằng chứng cho phép nhân/chia scale; adapter giữ decimal text và giá chính xác, không làm tròn hoặc scale-convert.

Đối chiếu độc lập theo ngày dùng [CME Gold Futures specifications](https://www.cmegroup.com/markets/metals/precious/gold/specs) và [Yahoo Finance GC=F history](https://finance.yahoo.com/quote/GC%3DF/history/) (chart metadata: COMEX future, currency USD). CME Gold là futures, giá trên mỗi troy ounce; đây là sanity check về quy mô/đơn vị cho sản phẩm khác, không phải spot quote cùng feed.

| Ngày | HistData sample raw timestamp và Bid/Ask | GC=F range trong ngày | Kết quả |
|---|---|---|---|
| 2024-03-08 | `16:59:59.069`, `2178.965000 / 2179.665000` | USD 2,161.20–2,203.00 | Quy mô giá tương thích; spot/futures và giờ quote khác nhau |
| 2024-10-31 | `00:00:00.222`, `2784.315000 / 2784.715000` | USD 2,741.80–2,801.20 | Bid/Ask nằm trong vùng giao dịch futures trong ngày |
| 2025-03-07 | `16:59:57.280`, `2909.355000 / 2910.445000` | USD 2,905.30–2,938.80 | Bid/Ask nằm trong vùng giao dịch futures trong ngày |
| 2025-10-31 | `00:00:00.090`, `4005.275000 / 4006.035000` | USD 3,982.30–4,059.90 | Bid/Ask nằm trong vùng giao dịch futures trong ngày |

Kết luận price: scale quan sát phù hợp với vàng USD ở mức khoảng USD 2k–4k, không có dấu hiệu sai hệ số 10/100/1000. Diễn giải USD/troy ounce là phù hợp với quy ước XAUUSD và CME reference, nhưng chưa được HistData xác nhận trực tiếp cho feed này. **Đơn vị contract giữ `PROVISIONAL/UNKNOWN`** cho đến khi có metadata trực tiếp hoặc một spot benchmark độc lập tại timestamp khớp sau khi timezone được giải quyết. Spread chỉ có thể tính từ `Ask-Bid`; không đại diện spread executable của venue khác.

Không có reconciliation tick-for-tick: Yahoo/CME reference là futures daily OHLC, không phải XAUUSD spot; LBMA gold auction là benchmark USD/troy ounce ở hai thời điểm mỗi ngày nhưng dữ liệu historical truy xuất miễn phí không sẵn có trong môi trường. Không dùng futures làm nhãn lại hoặc trộn vào dataset HistData.

## 5. Session hours, coverage và gap

- HistData FAQ tuyên bố EST không DST và có status report cho mỗi archive; status báo gaps trên 60 giây, average interval và maximum gap. Tuyên bố này là metadata nguồn, không phải bằng chứng UTC độc lập.
- Các status file mẫu thường cho thấy khoảng nghỉ gần một giờ mỗi ngày, nhưng giờ raw thay đổi theo các kỳ trong bảng timezone. Có gap phụ từ khoảng một phút tới nhiều phút và ngày nghỉ/đóng sớm; không đủ nguồn authority để phân loại từng gap.
- Coverage kiểm được: 6 tháng transition, 155 ngày có rows (theo tổng archive), cộng 2 tháng pilot. Không xác nhận đủ mọi phiên/ngày, không suy extrapolate thành coverage năm.
- Volume CSV là 0; HistData FAQ nói họ bỏ volume vì volume forex broker-specific. Chuẩn hóa thành `null/unavailable`, không diễn giải 0 thành không giao dịch.
- Với dataset riêng, giữ status report nguyên trạng ngoài Git; so sánh mỗi gap quan sát với status report, nhưng phân loại market closure chỉ khi có lịch độc lập.

## 6. Dataset contract đề xuất: `HISTDATA-XAUUSD-ASCII-TICK-V1`

Adapter đề xuất riêng: `tools/histdata_xauusd_adapter.py`; contract không gắn với `OANDA_Global-Demo-1`, `XAUUSD.sml`, hoặc execution venue.

| Field | Kiểu/ý nghĩa | Quy tắc |
|---|---|---|
| `dataset_id` | constant | `HISTDATA-XAUUSD-ASCII-TICK-V1` |
| `source_id` | string | `HistData` |
| `source_symbol` | string | `XAUUSD` / `XAU/USD`; provider feed identity, không phải broker symbol |
| `source_timestamp_text` | string | Giữ đúng `YYYYMMDD HHMMSSNNN` từ file; không rewrite |
| `timestamp_utc` | nullable ISO-8601 UTC | Bắt buộc null cho đến khi timezone mapping được xác minh độc lập |
| `source_row_seq` | unsigned integer | 1-based physical row trong member CSV; ổn định khi parse lại, không gọi là exchange sequence |
| `bid`, `ask`, `spread` | decimal string/decimal | Parse chính xác; `spread=ask-bid`; từ chối giá không hữu hạn, `<=0`, hoặc `ask<bid`; không làm tròn/scale |
| `price_unit` | enum/string | `PROVISIONAL_USD_PER_TROY_OUNCE`; qualification vẫn UNKNOWN |
| `source_volume` | nullable decimal | `null`; raw 0 giữ trong source evidence nhưng semantic là unavailable, theo FAQ |
| `source_file`, `archive_member`, `source_status_file` | provenance | Relative IDs, member names, SHA-256; không lưu raw content trong repo |

Manifest cần ghi retrieval UTC, page/form route, HTTP status/content type, byte count, ZIP SHA-256, CSV/status member names và uncompressed sizes, parser version, archive month, row count, first/last raw timestamp, invalid/duplicate/out-of-order counts, status file hash và timestamp mapping authority. Partition tháng dùng tháng raw/source archive. Query range nếu UTC được xác minh phải là nửa mở `[start_utc,end_utc)`; trước đó chỉ cho phép truy cập raw-time view, không tạo UTC partition. Phân biệt `ARCHIVE_MISSING`, `DOWNLOAD_ERROR`, `PARSE_ERROR`, `PROVIDER_REPORTED_GAP`, `UNCLASSIFIED_GAP`, `MARKET_CLOSED_AUTHORITY`; không biến thiếu file hoặc gap thành zero ticks. Resume chỉ khi source hash, parser/schema version và authority refs bất biến.

### P01 có thể tái sử dụng

- Có thể tái dùng các primitive độc lập nguồn sau khi adapter có schema tests riêng: `tools/r1_data_validator.py::_parse_finite_float`, `_iter_csv_rows` (nếu path/encoding phù hợp), quote invariants và ý tưởng hash/readback/partition accounting.
- Không tái sử dụng nguyên trạng `validate_dataset()` hoặc biểu đồ session/cost/calendar: nó yêu cầu broker probe, session authority, calendar PIT, cost/symbol-spec authority và semantics `XAUUSD.sml`/R1. Không được nới lỏng validator để nhận HistData.
- Không tái sử dụng `tools/r1_mt5_data_export.py`: đây là exporter gọi MT5 và gắn broker/session/calendar/cost. Chỉ mẫu generic như `sha256_file` hoặc path safety có thể tham khảo độc lập.
- Đây là đề xuất contract/adapter; task này không thêm adapter code, validator changes, test fixtures hoặc data manifest vào repo.

## 7. Acceptance matrix và next evidence

| Tiêu chí | Kết quả |
|---|---|
| Quyền dùng cho nghiên cứu cá nhân | `GO_WITH_LIMITS`: trang HistData nêu tải free và mục đích backtesting; license tái phân phối/xuất bản là UNKNOWN |
| Raw pilot ZIP | `PASS`: tải lại, SHA trùng báo cáo 002, ZIP CRC/member hợp lệ |
| Mẫu DST 2024–2025 | `PASS_WITH_LIMITS`: sáu archive tải và parse; mẫu thu cho thấy chuyển gap cần nghiên cứu thêm |
| Timezone fixed UTC−5 hay America/New_York | `UNKNOWN / BLOCKER`: chưa có timestamp UTC độc lập, mẫu gap mùa thu không khớp một crosswalk duy nhất |
| Price scale | `PASS_WITH_LIMITS`: quan sát giá giữ nguyên decimal; independent CME futures daily range xác nhận magnitude, không phải tick reconciliation |
| Giá/đơn vị contract | `UNKNOWN / BLOCKER`: USD/troy oz plausible, nhưng chưa được vendor xác nhận rõ cho feed này hoặc so cùng spot timestamp |
| Session/coverage/gaps | `PARTIAL`: status files và sáu tháng đo được; không chứng nhận coverage hoàn chỉnh hay gán nguyên nhân tất cả gaps |
| Dataset contract và adapter proposal | `PASS`: hợp đồng riêng; mô tả module P01 có thể/không thể tái sử dụng |
| Không trộn nguồn, không raw commit, không backtest/DEV/HOLDOUT, không sửa production/preregistration | `PASS` |

Để mở lại qualification cần: (1) độc lập timestamp/UTC anchor trên cùng quote hoặc tài liệu nguồn rõ ràng qua cả bốn DST transitions; (2) vendor/spec xác nhận unit và scale của XAU/USD hoặc đối chiếu spot benchmark cùng thời điểm/timezone; (3) điều khoản quyền sử dụng cụ thể nếu có redistribution/publishing; (4) sau đó mới lập coverage inventory theo ngày/tháng và phân loại gap với market-hours authority. Không tự mở full acquisition trong task này.

## 8. Git handoff

- Chỉ thay đổi báo cáo này và entry trong `CHANGELOG.md`.
- Raw ZIP giữ ngoài repo; không sửa preregistration, validator, exporter, baseline hoặc manifests P01.
- Không chạy tests/backtest/DEV/HOLDOUT.
- Dừng tại `BLOCKED_EVIDENCE` để Tech Lead review.
