# R1-CAL-001 — Historical Economic Calendar Authority

**Ủy quyền:** `R1-DO-026` · **Pha:** `P02` · **Ưu tiên:** `P0`\
**Trạng thái:** `BLOCKED_DATA_AUTHORITY`\
**Ngày kiểm tra:** 2026-12-15 (UTC)\
**Repository:** `quan0604/ai_trading_copilot` · **Branch:** `research/r1-xauusd-quant-to-bot`\
**Base/HEAD lúc bắt đầu:** `b25ab6e8d175f646a713886698b34970dcd805c5`

## Kết luận

Không tìm được nguồn miễn phí đã xác minh vừa cung cấp lịch USD High-impact cho năm 2025, vừa lưu bằng chứng point-in-time (PIT) về điều lịch thực sự được biết tại các cutoff H1/H2. Không có CSV lịch được thu thập. `known_at_utc` không được suy diễn từ thời điểm sự kiện, thời điểm tải hiện nay hoặc revision của số liệu kinh tế.

Do đó chưa thể xác nhận 365 ngày coverage, phân biệt ngày không có tin với ngày thiếu dữ liệu, hoặc chứng nhận authority. Inventory đánh dấu từng ngày là `NOT_ASSESSED_SOURCE_DATA_NOT_ACQUIRED`; không ngày nào được gán là ngày không có sự kiện. Chi tiết máy đọc được ở [R1_CALENDAR_AUTHORITY.json](R1_CALENDAR_AUTHORITY.json) và [R1_CALENDAR_COVERAGE_INVENTORY.json](R1_CALENDAR_COVERAGE_INVENTORY.json).

## Đối chiếu yêu cầu Preregistration

Theo `R1-AMB-012`, lịch cần có taxonomy rõ ràng, event identity, timestamp theo UTC và manifest có hash. H1 loại ngày nếu tại London Open lịch đã biết có sự kiện USD High trong `[LO, LO + W]` (baseline `W=3h`, các ô grid tới `4h`). H2 kiểm tra signal close và entry trên biên đóng `±30 phút`. Nếu lịch hoặc timestamp không xác minh được thì phải `BLOCKED_DATA_AUTHORITY`; không được bỏ bộ lọc.

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Taxonomy USD High | Một số nguồn có nhãn impact/importance; chưa chứng minh taxonomy tương đương và bao phủ toàn bộ nguồn cần lọc | BLS/BEA không cung cấp taxonomy “USD High” kiểu lịch FX |
| Event ID / occurrence ID | Có ở MQL5; Forex Factory có event/group IDs | IDs không tự chứng minh snapshot lịch tại cutoff |
| Scheduled timestamp | Có ở một số archive; quy ước timezone/source có khác biệt | Cần exact time hoặc trạng thái time-mode và đối chiếu UTC |
| Revisions | Có revision của actual/previous value tại một số nguồn | Revision giá trị đã công bố không phải lịch sử sửa giờ/schedule |
| `known_at_utc` | **Không có bằng chứng đủ điều kiện** | Không thể tái dựng chỉ từ snapshot hiện nay |
| Coverage theo ngày 2025 | **Chưa xác minh** | 365 ngày đều ở trạng thái chưa đánh giá; không có ngày “no event” được chứng nhận |
| H1/H2 cutoff PIT | **BLOCKED** | Không thể chứng minh trạng thái lịch tại cutoff H1 hoặc H2 |

## Nguồn đã xem

| Nguồn | Có thể cung cấp | Giới hạn đối với R1 |
|---|---|---|
| [MQL5 Calendar structures](https://www.mql5.com/en/docs/constants/structures/mqlcalendar), [CalendarValueHistory](https://www.mql5.com/en/docs/calendar/calendarvaluehistory), [Calendar change tracking](https://www.mql5.com/en/book/advanced/calendar/calendar_change_last) | Taxonomy `NONE/LOW/MODERATE/HIGH`; `event_id`, value/occurrence `id`, revision của chỉ số, time mode; truy vấn khoảng lịch sử | Timestamp API dùng trade-server timezone. Tài liệu nói chỉ có trạng thái hiện tại của entry, không có history của các thay đổi hay thời điểm thay đổi. Cần tự lưu snapshot liên tục để có PIT. Không xuất được `known_at_utc` lịch sử từ API hiện tại. |
| [Forex Factory calendar archive (third-party free export)](https://www.forexfactory.com/thread/549773-plot-news-downloader-version-400) | Bài đăng mô tả dữ liệu lịch từ 2007, UTC export, currency/impact/description, FF event ID và group ID; có actual, forecast, previous và revised value | Đây là bản tổng hợp lịch sử tải hiện nay; bài đăng không cung cấp log thời điểm lịch/schedule từng được thêm hoặc sửa. Revisions là revision giá trị, không phải PIT schedule history. Chưa thu thập hay audit file 2025 theo từng ngày. |
| [BLS 2025 release schedule](https://www.bls.gov/schedule/2025/) | Lịch phát hành chính thức, giờ Eastern; trang ghi last modified 2025-10-10 | Không có USD-impact taxonomy hoặc occurrence IDs; trang được sửa trong năm và không cung cấp snapshot/change log tại từng cutoff. Không đại diện mọi sự kiện USD cần phân loại. |
| [BEA 2025 release schedule](https://www.bea.gov/sites/default/files/2024-09/2025-News-Release-Schedule.pdf) | Lịch phát hành chính thức theo ngày/giờ cho nhóm công bố BEA | Phạm vi chỉ một cơ quan; không có impact taxonomy/IDs hay lịch sử PIT thay đổi. |
| [FRED release dates API](https://fred.stlouisfed.org/docs/api/fred/releases_dates.html), [ALFRED](https://alfred.stlouisfed.org/) | Release IDs/dates; ALFRED cho phép xem vintage của dữ liệu kinh tế theo thời điểm lịch sử | Release date không phải full scheduled calendar snapshot/time; ALFRED vintages là vintage số liệu đã công bố, không chứng minh khi nào lịch sự kiện tương lai hoặc mức impact được biết. API cần key và không chứng minh phân loại USD High. |
| Investing.com, Trading Economics, Myfxbook | Được khảo sát như ứng viên lịch công khai/miễn phí | Chưa tìm được tài liệu public đủ chứng minh miễn phí, đầy đủ snapshot lịch sử, revisions schedule cùng `known_at_utc` và 365-day coverage. Không dùng làm authority. |

## Static review: MQL5 exporter và validator

### `tools/mql5/R1_ExportEconomicCalendar.mq5`

- Exporter chỉ gọi `CalendarValueHistory()` trên database hiện có trong terminal và ghi thời điểm export hiện tại vào `export_utc_iso`. Đây không phải `known_at_utc` lịch sử.
- CSV có `event_id`, `occurrence_id` (từ `MqlCalendarValue.id`), `importance`, server timestamp, UTC timestamp, time mode và export provenance. Không có `known_at_utc`, lịch sử schedule revision, thời điểm revision, hoặc inventory chứng minh ngày rỗng.
- Event ID mô tả loại sự kiện; occurrence/value ID định danh lần công bố. `revision` trong MQL5 là revision của chỉ số theo reporting period, không ghi lịch sử sửa lịch/schedule.
- Phép chuyển server time sang UTC trong script giả định offset `+2/+3` và quy tắc DST Hoa Kỳ. Cần xác minh với timezone/offset thực tế của trade server và lịch sử DST trước khi dùng timestamp. Official MQL5 docs xác định lịch dùng trade-server time; điều này không tự xác nhận UTC mapping của exporter.
- Khoảng input mặc định bắt đầu `2024-12-01` và kết thúc `2026-01-05`; cần lọc/cắt chính xác DEV `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)` khi thu. Script có guard tài khoản Demo/server/company/currency và xóa output nếu các lỗi export/time conversion đã đếm được.
- Chưa compile hoặc chạy bằng MT5/MetaEditor trong Cloud Linux. Không coi static review là runtime evidence.

### `tools/r1_data_validator.py`

- `_read_calendar_pit` cần `utc_iso` hoặc `scheduled_utc`, `currency`, `importance`, và `known_at_utc`; thiếu `known_at_utc` bị lỗi. Nó kiểm cutoff H1 đến `LO+4h` và H2 `06:30–17:30Z` bằng thời gian biết trên từng row.
- `_verify_calendar_authority` cần `point_in_time_verified`, method/evidence reference, source, `known_at_utc`, SHA-256 khớp CSV, danh sách ngày verified-no-event tường minh và bằng chứng hash cho ngày rỗng.
- Reader hiện tại không xác minh event/occurrence ID tồn tại hoặc unique, không kiểm timezone nguồn, cũng không kiểm nội dung nguồn gốc/time-series chứng minh `known_at_utc`. Boolean, chuỗi `pit_method`, ngày authority và SHA tự khai không thay cho bằng chứng snapshot độc lập. Đặc biệt, validator không thể phát hiện một `known_at_utc` bị điền hồi tố nếu bản thân field không có chứng cứ nguồn.
- Theo giới hạn task, validator/research authority không được sửa trong công việc này. CSV exporter hiện tại không tương thích với PIT contract vì thiếu cột `known_at_utc`; thêm cột bằng `export_utc_iso` sẽ sai nghĩa và không được làm.

## Coverage, tests và quyền truy cập

- Coverage inventory: 365/365 ngày năm 2025 được ghi rõ là chưa đánh giá vì không có nguồn dữ liệu được lấy và kiểm chứng. `verified_no_event_days=0` có nghĩa không có ngày nào được xác minh là rỗng, không có nghĩa mọi ngày đều có tin.
- [Test evidence](R1_CALENDAR_TEST_EVIDENCE.json): `pytest -q tests/test_r1_data_export.py` không chạy vì lệnh `pytest` không có; `python -m pytest -q tests/test_r1_data_export.py` cũng không chạy vì module `pytest` không được cài. `python -m py_compile tools/r1_data_validator.py` kết thúc thành công (chỉ kiểm tra cú pháp, không phải test). Không cài thêm package trong task này. Không có test pass được tuyên bố.
- Repository clone được từ GitHub. Branch và HEAD ban đầu khớp chỉ thị; working tree sạch. Git remote là `origin` tới repo public. Push permission chưa được chứng minh bởi clone/ls-remote; sẽ xác minh ở thao tác push.
- Không chạy DEV, HOLDOUT, backtest hoặc MT5 runtime.

## PO_ACTION_REQUIRED

MT5 Terminal/MetaEditor trên Windows không có trong Cloud Linux. PO cần cung cấp:

1. Nếu cần kiểm tra khả năng truy vấn/độ phủ của terminal: compile `tools/mql5/R1_ExportEconomicCalendar.mq5` trong MetaEditor, chạy chỉ trên đúng MT5 Demo đã nêu trong guard, rồi gửi `R1_CALENDAR_USD_2025.csv`, log Journal có số lượng/error summary, MT5 build, server/timezone/offset được quan sát và SHA-256 của CSV. Không gửi credentials, số tài khoản hoặc log có thông tin nhạy cảm. Artifact này chỉ kiểm tra export/coverage/timestamp draft, **không** chứng nhận PIT.
2. Để mở blocker PIT: cung cấp archive/snapshot hoặc change log được lưu trước các cutoff liên quan, có event identity, trạng thái lịch/scheduled timestamp trước và sau mỗi thay đổi, UTC capture time đáng tin cậy, timezone mapping, taxonomy mapping và bằng chứng hash; phải bao phủ đủ các ngày/sự kiện có liên quan cả H1 và H2. Một file lịch được tải hôm nay hay xác nhận bằng văn bản “không sửa hồi tố” không đủ.

Sau khi nhận artifacts, cần đối chiếu coverage từng ngày, kiểm cutoff H1/H2, cập nhật authority JSON từ `DRAFT/BLOCKED` chỉ khi evidence đạt yêu cầu, rồi review lại tương thích validator. Trạng thái hiện tại dừng tại `BLOCKED_DATA_AUTHORITY`.
