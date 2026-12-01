# GD0-MQL5-004 — MT5 Runtime Preparation

- **Task:** GD0-MQL5-004
- **Status:** READY FOR REVIEW
- **Ngày khảo sát:** 2026-12-01, Asia/Ho_Chi_Minh
- **Branch/worktree:** feature/gd0-mql5-parity
- **HEAD khảo sát:** dc4efb83a7eeb601d9dafebb04098b4e0e9f8ca1
- **PR:** #2, Draft/Open, chưa merge
- **Pine được PO chấp nhận:** c17435d3b7c18426aa45bf359b005037673ab29b
- **Phạm vi:** chuẩn bị môi trường, SET và checklist. Không sửa EA/Pine/baseline/preset; không đăng nhập tài khoản; không chạy Strategy Tester hay backtest.

## 1. Tóm tắt

Đã xác nhận máy có MT5/MetaEditor MetaQuotes build được chỉ ra là 6230, MT5/MetaEditor Exness 6230, và MT5/MetaEditor Eightcap 6320. Hiện không có terminal hoặc MetaEditor process nào đang chạy. Build được đọc từ Version Resource của executable; màn hình Help > About chưa xác nhận.

Hai bộ SET A/B đã tạo từ templates GD0-MQL5-003. Đã điền bốn thông số TV theo META do PO cung cấp: tick size 0.001, quantity step 0.01, point value 1.0, FX rate 1.0. Preset, PAPER, M5 warmup và logging giữ nguyên. Sentinel timezone vẫn giữ; EA sẽ từ chối chạy cho tới khi PO xác nhận timezone broker.

Chưa xác nhận tài khoản demo đang hoạt động, symbol cụ thể, server timezone/DST, M5 history hay tick history từ server. Không có kết luận chọn broker.

## 2. MT5 environment

| Bản cài | Terminal / MetaEditor version resource | Data Folder ID | MQL5\\Experts | MQL5\\Scripts |
|---|---:|---|---|---|
| MetaQuotes MT5 | 5.0.0.6230 / 5.0.0.6230 | D0E8209F77C8CF37AD8BF550E51FF075 | Có | Có |
| Exness MT5 | 5.0.0.6230 / 5.0.0.6230 | 53785E099C927DB68A545C249CDBCE06 | Có | Có |
| Eightcap Global MT5 | 5.0.0.6320 / 5.0.0.6320 | 492CD01931BD0D07A159AEF5B29BF32C | Có | Có |

Đường dẫn cài đặt lần lượt là C:\\Program Files\\MetaTrader 5, C:\\Program Files\\MetaTrader 5 EXNESS và C:\\Program Files\\Eightcap Global MT5 Terminal. Không tìm thấy bản cài OANDA-branded trong Start Apps hoặc các vị trí cài chuẩn đã rà; điều đó không loại trừ việc có thể kết nối một server OANDA từ terminal khác.

Dạng đường dẫn data folder, không chứa tên người dùng:

- MetaQuotes: %APPDATA%\\MetaQuotes\\Terminal\\D0E8209F77C8CF37AD8BF550E51FF075
- Exness: %APPDATA%\\MetaQuotes\\Terminal\\53785E099C927DB68A545C249CDBCE06
- Eightcap: %APPDATA%\\MetaQuotes\\Terminal\\492CD01931BD0D07A159AEF5B29BF32C
- Common Files: %APPDATA%\\MetaQuotes\\Terminal\\Common\\Files

Các thư mục Experts và Scripts tồn tại ở cả ba data folder. Thư mục Tester\\Files trực tiếp dưới ba data folder chưa tồn tại tại thời điểm khảo sát. Tester agent có thể dùng sandbox riêng dạng Tester\\Agent-<host>-<port>\\MQL5\\Files sau khi được tạo. Tuy nhiên EA v1.1 và Feed Inspector mở file với FILE_COMMON; CSV của chúng được ghi vào Common\\Files, không phải Tester\\Files. Common\\Files đang tồn tại và chưa có file EMA920_v11_*.csv hoặc GD0_FEED_*.csv.

Để tránh cài nhầm vào terminal khác, PO mở đúng instance MT5 rồi chọn File > Open Data Folder; dùng chính đường dẫn UI đó để cài. MetaTrader mô tả Experts/Scripts trong MQL5 và Tester agents riêng; FILE_COMMON trỏ tới Terminal\\Common\\Files ([cấu trúc thư mục MT5](https://www.metatrader5.com/en/terminal/help/start_advanced/structure), [MQL5 FILE_COMMON/FileOpen](https://www.mql5.com/en/docs/constants/io_constants/fileflags), [tester agent files](https://www.mql5.com/en/docs/files/fileopen)).

### Demo và broker candidates

| Thứ tự khảo sát | Bằng chứng công khai về MT5 Demo | Trạng thái trên máy / điều chưa xác minh |
|---|---|---|
| OANDA | OANDA Global Markets có hướng dẫn tạo demo MT5, nhưng áp dụng theo quốc gia đủ điều kiện; trang nêu có CFD kim loại. [MT5 guide](https://help.oanda.com/bvi/en/faqs/mt5-user-guide-bvi.htm), [tạo demo](https://www.oanda.com/bvi-en/skills-and-insights/education/platforms-and-tools/oanda-platforms/how-to-create-demo-account/) | Chưa có OANDA-branded terminal được phát hiện. Tài khoản demo, quyền truy cập theo khu vực, symbol và history chưa xác nhận. |
| Exness | Exness công bố demo Standard MT5 và XAUUSD trong danh sách instrument; khả dụng thực tế còn tùy account/platform. [demo](https://get.exness.help/hc/en-us/articles/360013191919-Real-and-demo-accounts), [instruments](https://get.exness.help/hc/en-us/articles/360010646760-Available-trading-instruments) | Có terminal Exness build 6230. Không mở terminal/đăng nhập; demo account, server, symbol và history chưa xác nhận. |
| Eightcap | Eightcap xác nhận MT5 demo; bảng instrument công khai liệt kê XAUUSD và MT5. Bảng thông số hiện tìm thấy là tài liệu cũ, chỉ dùng để sàng lọc, không thay thế specification trong terminal. [demo FAQ](https://www.eightcap.com/en-uk/faqs/can-i-use-metatrader-5-with-a-demo-account/), [instrument specification PDF](https://www.eightcap.com/wp-content/uploads/sites/42/2023/07/Eightcap_Instrument_and_Specifications.pdf) | Có terminal Eightcap build 6320. Không mở terminal/đăng nhập; demo account, server, symbol và history chưa xác nhận. |

Khả năng mở demo theo website không chứng minh PO có tài khoản demo đang hoạt động hoặc rằng server lưu đủ lịch sử. Chọn broker vẫn là quyết định của PO theo GD0-DEC-001. Không truy cập credentials, không tạo tài khoản và không gửi thông tin cá nhân.

## 3. Source và SET A/B

Source đúng tại HEAD giao:

- EA: src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5 — SHA-256 752a1eeacef885da3ca8ca8a40dffbd1ce8edf8a83758cd6176657b52416ba87
- Feed Inspector: src/mql5/scripts/GD0_Feed_Inspector.mq5 — SHA-256 0d07e6357a9f6f0fa3c68711ede3922d1543a27295db7c7fc2b23f2a13b80d34

SET đã chuẩn bị:

- configs/mt5/V31-A-20261127_GD0-MQL5-004_prepared.set
- configs/mt5/V31-B-20261130_GD0-MQL5-004_prepared.set

| Input | A | B | Ghi chú |
|---|---:|---:|---|
| InpPreset | 1 | 2 | Chọn preset đóng băng A/B; EA gán CONFIG_ID tương ứng |
| InpMode | 0 | 0 | PAPER |
| InpCalcBars | 1500 | 1500 | Warmup |
| InpTVTickSize | 0.001 | 0.001 | META Pine của PO |
| InpTVQtyStep | 0.01 | 0.01 | META Pine của PO |
| InpTVPointValue | 1.0 | 1.0 | META Pine của PO |
| InpTVFxRate | 1.0 | 1.0 | META Pine của PO |
| InpServerTZ | 2 | 2 | SRV_TZ_UNSET |
| InpServerGMT | 99 | 99 | Fixed-offset sentinel |
| InpRunId | rỗng | rỗng | EA tự sinh AUTO_TIME_SEQ; kiểm tra RUN_ID trong META/tên file |
| InpLogCSV / InpLogCandidates | true | true | Giữ logging |

Các giá trị TV được nhập giống nhau cho A/B vì lấy từ cùng META OANDA:XAUUSD M5 do PO cung cấp. InpServerTZ/GMT cố ý chưa đặt. Không sửa hai template nguồn.

A/B chọn bằng InpPreset, sau đó source gọi SetPresetA/SetPresetB và gán lại toàn bộ nhóm cấu hình preset; các input chiến lược còn lại trên form không ghi đè nhóm cấu hình đó khi chạy preset A/B. Những tham số ngoài JSON vẫn có ảnh hưởng vận hành/parity và đã được kiểm soát riêng: InpCalcBars (warmup), bốn InpTV* (rounding/sizing theo META), InpServerTZ/GMT (UTC/session conversion), InpMode (guard PAPER), logging và RUN_ID. Sai TV spec hoặc timezone có thể làm kết quả sai; sentinel khiến EA dừng thay vì giả định timezone. Không thay đổi logic hay giá trị preset.

Expected CONFIG_ID: A = V31-A-20261127; B = V31-B-20261130. InpRunId để trống dùng bộ sinh thời gian + sequence của EA. Nếu PO nhập tay, RUN_ID chỉ được có chữ số, tối đa 16 ký tự, duy nhất với CONFIG_ID đó; EA từ chối ghi đè log đã tồn tại.

### Changelog riêng của task

Đã tạo hai bản SET đã điền TV META và handover này. EA, Feed Inspector, Pine, baseline, preset JSON và logic không đổi. Không chạy compiler hoặc tester trong phiên này.

## 4. Checklist PO — cài và compile

1. Chọn terminal instance gắn với broker mà PO muốn khảo sát. Không mở tài khoản live; nếu tạo/đăng nhập thì chỉ Demo và PO tự nhập thông tin riêng trong MT5.
2. Trong MT5 chọn File > Open Data Folder. Lưu ý data folder sẽ khác nhau giữa MetaQuotes, Exness và Eightcap.
3. Chép nguyên trạng src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5 vào <Data Folder>\\MQL5\\Experts\\GD0\\.
4. Chép nguyên trạng src/mql5/scripts/GD0_Feed_Inspector.mq5 vào <Data Folder>\\MQL5\\Scripts\\GD0\\.
5. Mở MetaEditor từ đúng terminal instance (F4), mở từng file vừa chép và Compile (F7). Xác nhận tên file nguồn, 0 errors, warnings nếu có, và kết quả compile; không bật auto-fix, không sửa source. EX5 là output local, không đưa vào Git.
6. Trong MT5 bấm Refresh ở Navigator. Chỉ tiếp tục nếu source/build và EA xuất hiện trong đúng terminal.

PO gửi lại: ảnh hoặc log tab Errors/compile cho cả hai file, che mọi account/server credential nếu vô tình xuất hiện. Không gửi login, password, account number, token hoặc MetaQuotes ID.

## 5. Checklist PO — broker, symbol, timezone và dữ liệu

### A. Broker/demo

1. PO chọn candidate và regulatory entity phù hợp; agent không lựa chọn thay PO. Tạo hoặc dùng Demo nếu PO quyết định. Không cần nạp tiền.
2. Trong Market Watch bật symbol list và xác nhận tên chính xác: XAUUSD hoặc symbol có suffix. Không thay tên symbol theo suy đoán.
3. Trên đúng symbol, chạy GD0 Feed Inspector sau khi compile để xuất specification; ghi lại symbol/path, currency, digits, point, trade tick size, contract size, volume min/step/max và stops level. Đây là thông số broker, không phải bốn thông số TradingView đã nhập vào SET.
4. Ghi account mode demo (hedging/netting) để hồ sơ đầy đủ; EA PAPER không đặt lệnh.

### B. Server timezone và DST

1. Giữ InpServerTZ=UNSET và InpServerGMT=99 cho tới khi xác minh được quy tắc giờ server bằng tài liệu broker hoặc so sánh timestamp server với UTC trên lịch sử đã tải.
2. Source chỉ hỗ trợ SRV_TZ_NY_CLOSE (UTC+2 mùa đông/UTC+3 trong DST Mỹ) hoặc SRV_TZ_FIXED với offset PO đã xác nhận từ UTC-12 tới UTC+14. Nếu broker có quy tắc khác, dừng tester và báo blocker; không ép gần đúng.
3. Xác minh quanh thời điểm đổi DST có liên quan đến audit window, đặc biệt các timestamp mơ hồ vào giờ lặp lại. Lưu bằng chứng server time và UTC đã dùng; không suy timezone từ vị trí địa lý broker.

### C. M5 OHLC và real tick history

GD0_Feed_Inspector có phạm vi cố định UTC [2026-01-01 00:00, 2026-11-28 00:00), nên bao phủ hết 27/11/2026. Nó tạo bốn file vào Common\\Files:

- GD0_FEED_<symbol>_<RUN_ID>_SPEC.csv
- GD0_FEED_<symbol>_<RUN_ID>_M5.csv
- GD0_FEED_<symbol>_<RUN_ID>_TICK_CHECK.csv
- GD0_FEED_<symbol>_<RUN_ID>_TICK_GAPS.csv

Inspector chỉ đọc local cache; khi terminal đang kết nối, nó bỏ qua truy vấn lịch sử và ghi trạng thái SKIPPED_TERMINAL_CONNECTED_TO_PREVENT_AUTOSYNC. Sau khi PO xác nhận timezone, nạp lịch sử trên terminal, ngắt kết nối theo hướng dẫn trong script, rồi chạy Inspector để lập snapshot local. Không coi snapshot đó là bằng chứng rằng toàn bộ cache đến từ server hay server vẫn đang cung cấp toàn bộ kỳ.

MT5 Tester đồng bộ lịch sử M1/ticks trước khi chạy. Ở chế độ real ticks, các phút không có tick hoặc tick không khớp bar có thể bị thay bằng tick mô phỏng; chọn mode real ticks không tự chứng minh 100% tick thật cho mọi phút ([MQL5 về real tick fallback và history synchronization](https://www.mql5.com/en/docs/runtime/testing)). Ghi lại tester Journal, report/history quality và phạm vi thực tế đã tải.

**Giới hạn của task này:** không chạy EA Strategy Tester từ 01/01 đến 27/11 vì đó là backtest dài hạn GĐ1. Inspector hiện có cũng là OFFLINE_CACHE_ONLY, không có chức năng chứng minh trực tiếp archive tick trên server. Vì vậy real tick history toàn kỳ 01/01–27/11 vẫn UNVERIFIED. Có thể xác nhận phần phạm vi audit tháng 11 bằng A/B tester runs; xác minh toàn kỳ cần broker cung cấp bằng chứng hoặc một data-only server probe được Tech Lead giao riêng trước GĐ1.

Feed Inspector đánh dấu khoảng tick dài là INVESTIGATE_NOT_MISSING_VERDICT. Không coi cuối tuần/ngày nghỉ thị trường là lỗi; đối chiếu quote sessions/holiday calendar trước khi phân loại. Không tự kết luận broker nào có feed gần OANDA:XAUUSD hơn khi chưa có dữ liệu cùng timestamp.

## 6. Checklist PO — Strategy Tester A/B (chỉ cửa sổ audit GĐ0)

Chỉ chạy sau khi timezone đã được PO xác nhận; SET hiện tại cố ý khiến OnInit từ chối chạy.

1. Tester chọn đúng EA v1.1, symbol chính xác từ Market Watch, timeframe M5. Không đổi preset hoặc chạy Optimization.
2. Model: Every tick based on real ticks. Kiểm tra Journal/report xem từng phút có real tick hay fallback; lưu history quality. Nếu model không có tick cho một phần, ghi rõ UNVERIFIED cho đoạn đó.
3. Period chỉ bao quanh cửa sổ audit Pine do PO cung cấp: UTC From 2026-11-01 17:00:00; UTC To 2026-11-27 17:00:00 exclusive. MT5 date controls có thể làm tester xử lý thêm bar trước/sau; dùng timestamp UTC trong CSV để cắt đúng cửa sổ, không ghép theo giờ server.
4. Deposit 2500, currency USD. Input InpCalcBars=1500; xác nhận META báo warmup requested/received/status đủ và run không thiếu dữ liệu. Không chỉnh các giá trị chiến lược khác.
5. Load file SET A, kiểm tra InpPreset=1, InpMode=0 (PAPER), bốn InpTV* đúng META. Sau đó chạy A một lần. Load SET B và lặp lại riêng một lần với InpPreset=2.
6. InpRunId đang rỗng để EA sinh AUTO_TIME_SEQ. Xác nhận hai lần chạy có CONFIG_ID và RUN_ID đúng trong header/tên file; nếu nhập thủ công, dùng hai chuỗi số khác nhau và kiểm tra chưa tồn tại file trùng. EA không ghi đè.
7. Chỉ dùng local tester agents; không dùng Cloud Network. Không đổi Expert source. Không bật real/live order; EA kiểm tra InpMode=PAPER, Strategy Tester và M5 trước khi chạy.
8. Mỗi CONFIG_ID phải có đủ 9 CSV: META, BAR, CANDIDATE, SIGNAL, LEG, SLMOVE, POSITION, SIZE_REJECT, SUMMARY. Output theo source dùng FILE_COMMON, nên tìm ở File > Open Shared Data Folder > Files, tương ứng %APPDATA%\\MetaQuotes\\Terminal\\Common\\Files.
9. Đối chiếu SUMMARY: run_complete=1, incomplete_reason=NONE, write_errors=0, skipped_bars=0 và process_resets=0 trước khi gọi run hoàn chỉnh. Kiểm tra first/last processed UTC, spread sample count, end_state và warmup trong META/SUMMARY.
10. EA replay warmup với entry tắt; META start_state_position=FLAT và equity khởi đầu. Trạng thái này không tự đồng bộ vị thế/equity Pine tại 01/11. Nếu Pine có vị thế mở trước auditFrom, ghi riêng trạng thái đầu kỳ; chưa thể tuyên bố state parity từ một run EA độc lập.
11. Giữ CSV/log thô trong data/mt5 hoặc thư mục riêng ngoài Git. Gửi đủ 9 file mỗi run, tester Journal/report, compile evidence và symbol/timezone specification để phân tích; không commit raw exports.

## 7. Kết quả và blocker

| Hạng mục | Kết quả |
|---|---|
| MT5/MetaEditor hiện có | Đã phát hiện ba cặp cài đặt; MetaQuotes/Exness build 6230, Eightcap build 6320 theo executable metadata. UI About chưa xác nhận. |
| MetaEditor compile EA và Feed Inspector | UNVERIFIED — PO thực hiện trong đúng terminal instance; chưa compile trong task này. |
| SET A/B | Đã tạo; bốn trường TV đúng số PO gửi; timezone sentinel giữ nguyên. |
| Demo account đang dùng | UNVERIFIED — không đăng nhập hoặc truy cập account data. Khả năng demo theo tài liệu broker là có điều kiện theo quốc gia/account. |
| Symbol specification, timezone/DST | UNVERIFIED — cần terminal server được PO chọn. |
| M5 OHLC và tick history từ server | UNVERIFIED — chưa sync/query server; Inspector chỉ đọc local cache. |
| Real ticks 01/01–27/11/2026 | UNVERIFIED; không chạy long-range tester trong task. |
| Strategy Tester A/B tháng 11 | Chưa chạy; cần PO chọn demo/broker và xác nhận timezone. |
| Logic Pine/EA, preset, baseline | Không đổi. |

## 8. Git / artifact review

PR #2 vẫn Draft/Open, chưa merge. Khảo sát được thực hiện trên HEAD đầu vào dc4efb83a7eeb601d9dafebb04098b4e0e9f8ca1. Hai template SET gốc và source code không đổi. Hai prepared SET, CHANGELOG entry và handover này được finalize trên branch feature/gd0-mql5-parity; PR được giữ Draft. Không có dữ liệu giao dịch thô hoặc EX5 trong artifact.

## 9. Backlog

- Xác minh archive tick server full period bằng data-only probe không chạy strategy hoặc bằng bằng chứng broker.
- Xác minh state Pine trước auditFrom và cách so sánh vị thế đang mở.
- Xác minh tester real-tick coverage/fallback theo từng khoảng và phân loại gap bằng broker session calendar.