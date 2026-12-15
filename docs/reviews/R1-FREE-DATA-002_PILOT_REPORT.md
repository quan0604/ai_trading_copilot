# R1-FREE-DATA-002 — Free Data Download Pilot

**Authorization:** R1-DO-031 · **Priority:** P0 · **Status:** READY_FOR_REVIEW
**Date:** 2026-12-15 (UTC) · **Repository:** `quan0604/ai_trading_copilot`
**Branch:** `research/r1-xauusd-quant-to-bot` · **Base HEAD:** `64ab197b4169f66accdc0adb50e0cf98ea81a7c7`

## Kết luận

- **Dukascopy direct feed:** NO-GO trong Cloud này. Hai request nhỏ tới `datafeed.dukascopy.com` trả HTTP 503 từ proxy, body `upstream connect error or disconnect/reset before headers. reset reason: connection timeout` (91 byte); không nhận dữ liệu từ provider. Không gọi S3 Requester Pays.
- **HistData Generic ASCII Tick:** GO cho pilot tải miễn phí và kiểm tra sơ bộ. Đã tải hai archive tháng 2024-08 và 2025-09 theo luồng tải miễn phí trên trang HistData; ZIP/CSV hợp lệ, có Bid/Ask, thứ tự timestamp tăng, không thấy quote sai trong hai tháng đã khảo sát.
- **Dataset qualification / sử dụng nghiên cứu:** NO-GO hiện tại. Mẫu chỉ gồm hai tháng; timezone áp dụng theo tuyên bố cố định EST (UTC−5) của HistData, chưa kiểm chứng độc lập qua giai đoạn DST; price scale/contract semantics chưa có nguồn độc lập; status file báo các khoảng trống. Kết quả này không thay thế OANDA Data Gate, cost authority hay preregistration hiện tại.

Không chạy backtest, DEV hoặc HOLDOUT; không sửa preregistration; không liên hệ OANDA; không trả phí. Raw ZIP được lưu ngoài repository tại `/workspace/shared/downloads/R1-FREE-DATA-002/`, không được stage/commit.

## Network và điều kiện truy cập

Cloud environment status lúc bắt đầu báo `network_policy.mode=unrestricted`, `state=enforced`, connectivity `connected`. Đây là trạng thái policy, không tự chứng minh endpoint hoạt động. Probe thực tế:

| Nguồn | Probe | Kết quả |
|---|---|---|
| Dukascopy | `https://datafeed.dukascopy.com/datafeed/XAUUSD/2024/07/15/00h_ticks.bi5` | HTTP 503, remote proxy `172.31.0.221`, 91 byte text báo upstream connect timeout; không phải phản hồi dữ liệu/provider. |
| Dukascopy | `https://datafeed.dukascopy.com/datafeed/XAUUSD/2025/09/15/00h_ticks.bi5` | Cùng HTTP 503 và cùng body; 91 byte. Không retry thêm. |
| HistData | Trang free download `/download-free-forex-historical-data/?/ascii/tick-data-quotes/xauusd/2024/8` và tương ứng 2025/9; POST form tải miễn phí tới `/get.php` | HTTP 200, `application/octet-stream`, file ZIP tải thành công cho cả hai tháng. Không dùng FTP/SFTP trả phí. |

HistData FAQ mô tả việc tải là miễn phí, Generic ASCII tick có các trường `DateTime,Bid,Ask,Volume`, Ask chỉ có trong định dạng này, và dữ liệu không có warranty/certification. FAQ khai báo timestamp theo EST cố định, không áp dụng DST. Trong dữ liệu tải được, trường Volume bằng 0; theo FAQ, HistData loại bỏ volume vì volume không có ý nghĩa chung giữa các broker. Không tìm thấy trong FAQ một cam kết cho phép tái phân phối dữ liệu; raw data được giữ riêng và không đưa lên GitHub.

Tài liệu đã tham khảo: [HistData free download](https://www.histdata.com/download-free-forex-data/), [HistData FAQ](https://www.histdata.com/f-a-q/), [Dukascopy data export](https://www.dukascopy.com/api/data/get/historical-data-export), [Dukascopy terms](https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/). Dukascopy Terms có hạn chế sử dụng/redistribution đã nêu trong báo cáo R1-FREE-DATA-001; public feed cũng chưa chứng minh được điều kiện sử dụng. Vì vậy chọn HistData cho pilot theo free browser flow, không mở feed Dukascopy khác.

## Download evidence

Tải lúc khoảng 2026-12-15 12:10 UTC. Hash là SHA-256 của raw ZIP tải về; ZIP chỉ tồn tại ngoài repository.

| Tháng | File ngoài Git | Kích thước | SHA-256 raw ZIP | Nội dung ZIP |
|---|---|---:|---|---|
| 2024-08 | `histdata_2024_08_try2.zip` | 41,193,194 bytes | `b8a47d911027bccd9a51ed1cdfc0241978551b9191ae52ca7d31da0df8b34ef6` | `DAT_ASCII_XAUUSD_T_202408.csv` (266,805,180 bytes), status `.txt` |
| 2025-09 | `histdata_2025_09.zip` | 42,366,355 bytes | `1d0114df8abfef5d93058be7458bd03f47a0ea2e36f3765a09c80a8952d83af9` | `DAT_ASCII_XAUUSD_T_202509.csv` (260,867,880 bytes), status `.txt` |

ZIP CRC/central directory đọc được; mỗi archive có đúng CSV tick và status report. Một request đầu tiên thiếu session token trả body rỗng; sau đó tải thành công bằng token/form hiện tại của trang. Không xem body rỗng đó là data file, và hash trên chỉ áp dụng cho hai ZIP hợp lệ.

## Tóm tắt chất lượng dữ liệu

CSV được đọc streaming trực tiếp từ ZIP; mỗi row phải có 4 trường, timestamp, bid và ask parse được, giá dương, Ask >= Bid. Timestamp được giữ nguyên làm chuỗi nguồn; ánh xạ UTC dưới đây cộng đúng 5 giờ theo quy ước EST cố định mà HistData công bố. Đây là phép chuyển theo metadata của provider, chưa phải xác minh độc lập rằng quy ước đó phản ánh timestamp thực.

| Chỉ tiêu | 2024-08 | 2025-09 |
|---|---:|---:|
| Số ticks | 5,929,004 | 5,797,064 |
| Ngày lịch có ticks | 26 | 26 |
| Timestamp đầu → cuối theo file | `2024-08-01 00:00:00.157` → `2024-08-30 16:59:59.539` | `2025-09-01 00:00:00.150` → `2025-09-30 23:59:59.328` |
| Row sai schema/quote không hợp lệ | 0 | 0 |
| Timestamp giảm thứ tự | 0 | 0 |
| Timestamp trùng liên tiếp | 0 | 0 |
| Spread min / median / p95 / max | 0.001 / 0.397 / 0.460 / 5.190 | 0.001 / 0.577 / 0.850 / 6.000 |

Price được lưu thành decimal với ba chữ số thập phân trong quan sát. Ví dụ Bid/Ask đầu file là 2442.585/2443.042 (2024) và 3474.405/3474.965 (2025), phù hợp bề ngoài với giá vàng USD/oz ở thời điểm đó. Đây chưa phải xác nhận chính thức về đơn vị, tick size hay hệ số chuyển đổi; không có phép nội suy hoặc scale conversion thực hiện.

Các cửa sổ mẫu một giờ theo giờ nguồn (08:00–09:00 EST cố định; tương ứng 13:00–14:00 UTC theo quy ước HistData):

| Cửa sổ UTC theo quy ước provider | Ticks | First → last source timestamp | Spread min / median / max |
|---|---:|---|---:|
| 2024-08-15 13:00–14:00 | 25,988 | `08:00:00.081` → `08:59:59.983` EST | 0.100 / 0.380 / 2.550 |
| 2025-09-15 13:00–14:00 | 13,454 | `08:00:00.137` → `08:59:59.836` EST | 0.264 / 0.540 / 1.240 |

Status report nêu 18 khoảng gap cho 2024-08 và 17 cho 2025-09; các dòng đầu cho thấy gap xấp xỉ 3,600 giây quanh 16:59:59–18:00:00 EST. Điều này nhất quán với lịch nghỉ hằng ngày trong file nhưng chưa chứng minh được mọi gap đều là lịch đóng cửa. Độ phủ ở đây chỉ là số ngày có row trong hai archive tháng, không phải xác nhận coverage đầy đủ của mọi phiên hoặc mọi ngày. File thứ hai có timestamp cuối ngày 30; file thứ nhất dừng ngày 30 lúc 16:59:59 EST.

## Đề xuất adapter và contract tách riêng

Không thay đổi tooling P01 trong task này. Có thể tái sử dụng các kiểm tra thuần dữ liệu của `tools/r1_data_validator.py` (quote hợp lệ, monotonicity, duplicate, hash/readback, partition coverage) trong adapter mới sau khi tách identity/provider assumptions. Không gọi hoặc nới lỏng exporter hiện tại vì exporter gắn với OANDA.

Đề xuất cho triển khai riêng sau khi được duyệt:

- `dataset_id`: `HISTDATA-XAUUSD-ASCII-TICK-V1`; `source_id=HistData`; quote feed được tách khỏi execution venue.
- Giữ raw ZIP ngoài Git; manifest lưu URL trang chọn file, retrieval UTC, HTTP status/content type/byte count, SHA-256, archive member names, parser version và status file hash.
- Chuẩn hóa row thành `source_timestamp_text`, `timestamp_utc`, `source_row_seq`, `bid`, `ask`, `spread`, `source_volume`. Giữ nguyên raw timestamp và sequence; UTC chỉ được chấp nhận sau khi quy tắc cố định UTC−5 được kiểm chứng qua DST/crossover và đối chiếu độc lập. `source_volume=0` phải đánh dấu unavailable/synthetic field, không diễn giải thành volume thực.
- Dùng khoảng thời gian UTC nửa mở `[start,end)`, phân vùng theo tháng nguồn; phân biệt missing archive, provider error, row parse failure, market closure và provider-reported gap. Fail closed khi timezone, scale hoặc file status không rõ.
- Chỉ dùng quote/spread HistData trong dataset riêng. Không gán dữ liệu cho `OANDA_Global-Demo-1`, `XAUUSD.sml`, hoặc dùng để thỏa mãn OANDA cost/spec authority.

## Acceptance criteria và quyết định

| Tiêu chí | Kết quả |
|---|---|
| Kiểm tra network sau cập nhật Cloud | PASS — status unrestricted/enforced; Dukascopy 503 proxy timeout; HistData free download thành công. |
| Thử Dukascopy, không dùng Requester Pays | PASS_WITH_LIMITS — hai direct-feed probe thất bại tại proxy; không truy cập S3. |
| HistData fallback Generic ASCII Tick | PASS — tải 2024-08 và 2025-09 không phí qua free browser flow. |
| Hash raw, Bid/Ask, timestamp, spread, row order, coverage | PASS_WITH_LIMITS — ZIP hash và quality metrics được ghi; UTC là phép đổi theo khai báo provider chưa kiểm chứng độc lập; coverage chỉ gồm hai tháng. |
| Đề xuất adapter/contract riêng để tái sử dụng P01 | PASS — thiết kế đề xuất, chưa triển khai code. |
| Không commit raw, không thay preregistration, không backtest/DEV/HOLDOUT | PASS. |

**GO:** tiếp tục một bước review/đặc tả riêng cho HistData adapter và contract, sau khi làm rõ quyền sử dụng/redistribution và xác minh timezone, scale, coverage qua DST. **NO-GO:** full acquisition, xác nhận dataset production-ready, hoặc dùng làm đầu vào nghiên cứu xác nhận/DEV/HOLDOUT. Không cần phương án PO tải mẫu thủ công vì egress tới HistData đã hoạt động. Dừng tại `READY_FOR_REVIEW`.

## Git handoff

- Base: `64ab197b4169f66accdc0adb50e0cf98ea81a7c7`; remote `origin` là `https://github.com/quan0604/ai_trading_copilot.git`.
- Chỉ thêm báo cáo này và entry CHANGELOG. Raw ZIP nằm ngoài repository.
- Preregistration không đổi; không sửa code hoặc manifest dữ liệu hiện tại.
- Commit, push và remote verification được ghi nhận trong handoff sau khi hoàn tất.
