# R1-DATA-003 — Báo cáo thu thập dữ liệu broker lịch sử

**Trạng thái** `BLOCKED_DATA_AUTHORITY`
**Ủy quyền** R1-DO-025 · P02 · P0
**Ngày** 15/12/2026, Asia/Ho_Chi_Minh

Theo R1-DO-025, ghi nhận nghiệm thu tooling offline P01. [QA R11](R1-DATA-002-R11_QA_REPORT.md) tại candidate `c133ecdf0421ce716bc9f61bff4828c32cc0d65e` có verdict `PASS_WITHIN_REVIEWED_SCOPE`. Kết quả probe P02 chưa chứng minh độ phủ lịch sử đủ cho full export. Không thực hiện full export, không cấp phép M1. Data Readiness giữ `DATA_PARTIAL`.

## Danh tính và phạm vi

| Mục | Kết quả |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Nhánh | `research/r1-xauusd-quant-to-bot` |
| Base HEAD | `45068e4a12ddb6450faf39737d37b9a1f29a36ad` |
| Môi trường | Windows, Python 3.13.1, MT5 build 6380 |
| Kết nối | Demo, `OANDA_Global-Demo-1`, OANDA Global Markets Limited, USD |
| Symbol | `XAUUSD.sml` |
| Phạm vi yêu cầu | `[2024-07-01T00:00:00Z, 2026-01-01T00:00:00Z)` |
| Phương pháp | API chỉ đọc, kiểm tra identity trước mỗi truy vấn, cửa sổ lấy mẫu giới hạn |

Thông số symbol hiện tại ghi trong preflight của [probe summary](R1_DATA_PROBE_SUMMARY.json). Thông số hiện tại chưa xác nhận thông số lịch sử 2025.

## Kết quả availability

| Hạng mục | Kết quả |
|---|---|
| Identity Demo | Đạt kiểm tra kết nối và trường identity của terminal |
| Real ticks | 16/26 cửa sổ có hàng trong biên epoch yêu cầu, tổng 7.270 tick; 10 cửa sổ không có hàng trong biên |
| Tick năm 2024 | Các cửa sổ đã lấy mẫu đều rỗng |
| Tick ngày 16/06/2025 | Các cửa sổ bổ sung đã thử đều rỗng; 17/06 lúc 14:00 có dữ liệu |
| M1 | 0/26 cửa sổ có bar trong biên. API range trả một bar ngoài biên ở mỗi cửa sổ; API from trả lỗi `-1 / Terminal: Call failed` trong 5 ca đối chiếu |
| Kiểm tra tick trong biên | Không thấy Bid/Ask không hợp lệ, timestamp đi lùi hoặc lệch giữa trường giây và millisecond trong các hàng được kiểm |
| Thời gian | Tick hiện tại khi diễn giải epoch thành UTC đi trước đồng hồ UTC khoảng 2 giờ. Chưa xác minh cơ sở thời gian lịch sử |
| Full export | Chưa thực hiện, thiếu authority hợp lệ |

[Probe summary](R1_DATA_PROBE_SUMMARY.json) ghi từng cửa sổ một phút tick và 15 phút M1. [Coverage inventory](R1_DATA_003_COVERAGE_INVENTORY.json) tổng hợp theo tháng. [Diagnostics](R1_DATA_PROBE_DIAGNOSTICS.json) ghi phép thử API thay thế và mẫu bổ sung quanh ngày 16/06/2025.

Khi truy vấn tick từ 01/07/2024 hoặc 16/12/2024, API `copy_ticks_from` trả các tick đầu ở 02/01/2025. Kết quả chỉ chứng minh phản hồi của các truy vấn đã thử. Mẫu rỗng ngày 16/06/2025 cũng chưa xác định được nguyên nhân. Cần lịch phiên và bằng chứng broker để phân biệt ngày nghỉ, giới hạn lịch sử, đồng bộ hoặc lỗi phía nguồn.

## Timestamp và session

[Timestamp authority](R1_TIMESTAMP_AUTHORITY.json) có trạng thái `DRAFT_UNVERIFIED_HISTORICAL`. [Session evidence](R1_SESSION_EVIDENCE_DRAFT.json) ghi các bằng chứng còn thiếu. Chưa có lịch nghỉ hoặc giờ đóng sớm được xác minh để miễn coverage.

[R1_DATA_MANIFEST](../research/R1_DATA_MANIFEST.md) đã ghi quy tắc GD0 UTC+2/+3 theo DST Hoa Kỳ. Chênh lệch hiện tại phù hợp với mức +2 giờ về độ lớn. Probe chưa chứng minh cách API biểu diễn mọi timestamp lịch sử hoặc quy tắc DST theo từng kỳ. Cần đối chiếu đồng thời đồng hồ broker và UTC có nguồn độc lập, gồm các biên DST. Không áp offset hai lần hoặc tự sửa timestamp.

## Nguyên nhân và blocker

Terminal báo `maxbars=100000`. Kết quả M1 ngoài biên và lỗi API phù hợp với giới hạn hoặc tình trạng cache đã ghi ở R1-DATA-002. Chưa có bằng chứng xác định nguyên nhân duy nhất hoặc xác nhận broker không còn dữ liệu trên máy chủ. Các timeout ở lần thử ban đầu đã hết khi chạy lại. Không thay đổi cấu hình MT5.

[Acquisition manifest](R1_DATA_003_ACQUISITION_MANIFEST.json) ghi chế độ chưa chọn, không có partition đã xuất và hash các bằng chứng. Bốn registry broker probe, session, quyết định M1 và spread source trong repository vẫn rỗng. Exporter còn yêu cầu session, calendar, cost, symbol spec và calendar CSV hợp lệ. Chưa có đủ bộ authority được phê duyệt để mở full export.

| Tiêu chí P02 | Kết quả |
|---|---|
| Kết nối và identity Demo | PASS |
| Probe lịch sử và đối chiếu API | PASS cho việc thu bằng chứng mẫu |
| Độ phủ tick liên tục và warm-up | BLOCKED — chưa chứng minh |
| M1 fallback | BLOCKED — chưa có quyền và chưa chứng minh dữ liệu |
| Timestamp lịch sử và session authority | BLOCKED |
| Full export và manifest partition | BLOCKED — chưa xuất |
| Data Readiness | DATA_PARTIAL |

## Bàn giao Decision Owner

1. Đề nghị DO điều phối CAL-001 để cung cấp lịch USD 2025 có PIT và evidence theo ngày.
2. Đề nghị DO điều phối COST-001 để cung cấp phí, swap, contract theo kỳ và chứng cứ nguồn spread nếu cần xem xét M1.
3. PO hoặc nguồn broker độc lập cung cấp chứng cứ giờ phiên, ngày nghỉ, đóng sớm và cặp thời gian broker/UTC có kỳ hiệu lực. Gửi `R1_TIMESTAMP_AUTHORITY.json` và `R1_SESSION_EVIDENCE_DRAFT.json` đã được đối chiếu qua kênh được duyệt. Không gửi số tài khoản hay credentials.
4. DO xem xét bằng chứng và quyết định quyền export. Nếu tick vẫn thiếu, trình DO quyết định riêng về M1 theo R1-AMB-005. Chỉ export khi các authority và registry bắt buộc hợp lệ.

## Kiểm thử và giới hạn

- [Công cụ probe](../../tools/r1_probe_historical_availability.py) chỉ gọi API đọc. [Test offline](../../tests/test_r1_historical_probe.py) kiểm biên, identity guard, OHLC, thứ tự và lỗi lặp.
- [Kết quả regression](R1_DATA_003_TEST_EVIDENCE.json) ghi 182 passed in 230.05s (0:03:50), exit 0.
- Có thể chạy lại bằng `python -B tools/r1_probe_historical_availability.py --output docs/reviews/R1_DATA_PROBE_SUMMARY.json` và dùng `--diagnostics` với một file đầu ra riêng để đối chiếu.
- Không lưu raw ticks, bars, credentials hoặc log tài khoản trong Git. Không chạy DEV/HOLDOUT, không giao dịch, không thay đổi research authority.
-

## Toàn vẹn baseline

| File | SHA-256 blob Git |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

Các file trên giữ nguyên so với base HEAD. Preflight exporter khi thiếu authority trả ValueError trước khi xuất. Bốn registry thật đều có 0 mục.

Dừng tại `BLOCKED_DATA_AUTHORITY` để Decision Owner điều phối bằng chứng còn thiếu.
