# R1-DATA-002-R8-QA — Báo cáo tái kiểm toán độc lập

**Status** `READY FOR REVIEW` · **QA verdict** `REMEDIATION_REQUIRED`

**Ủy quyền** R1-DO-018 · P01 · P0 · 15/12/2026, Asia/Ho_Chi_Minh

Candidate còn chấp nhận dữ liệu thiếu trong cửa sổ H1 W=4 và lịch đóng sớm do bên gọi tự khai. Bảng spread có thể đếm lại cùng một phép đo dưới các ID khác nhau. Exporter cũng nhận một lịch mà validator chặn vì thời điểm biết tin vượt hạn quyết định. Đề nghị Decision Owner xem xét các finding trước khi quyết định nghiệm thu P01.

## Phạm vi và danh tính

| Mục | Giá trị |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Worktree | `r1-prereg-lock` |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Target khóa | `3658069e8e6e4c98fb48434fb3333acbfdd03e59` |
| Base gốc | `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26` |
| QA evidence SHA | `06d36fee123d708ec1c591b59c3fd2b6cd65b663` |
| Môi trường | Windows, Python 3.13.1, Git 2.52.0, pytest, fixture tổng hợp và MT5 giả |
| Git ban đầu | Worktree sạch, HEAD và remote cùng trỏ target |

Đã đọc [Master Plan](../research/R1_MASTER_IMPLEMENTATION_PLAN.md), [Task Breakdown](../research/R1_TASK_BREAKDOWN.md), [Preregistration](../research/R1_PREREGISTRATION.md), các manifest dữ liệu/lịch/chi phí/symbol, [R7 QA](R1-DATA-002-R7_QA_REPORT.md) và [R8 remediation](R1-DATA-002-R8_REMEDIATION_REPORT.md). Đối chiếu diff từ R7 và các file pipeline so với base gốc. Kết quả áp dụng cho code và fixture offline tại target.

## Ma trận kiểm tra R7-QA-F01–F06

| Finding R7 | Kết quả QA | Bằng chứng và giới hạn |
|---|---|---|
| F01 — Coverage khi đóng sớm | Đạt một phần | Đóng 19:00Z vẫn phải đủ H2 trước đóng và quote phút cuối. Ca dương/âm độc lập xác nhận điều này. W=4 và tính xác thực của lịch đóng còn lỗi F01, F04 bên dưới. |
| F02 — Identity và kỳ evidence phí/spec | Đạt trong phạm vi kiểm tra cấu trúc | Đối chứng dương với evidence đủ trường, sau đó bỏ riêng server, source, effective_to, symbol, contract_size hoặc period. Validator từ chối đúng trường bị bỏ. Tính xác thực của tài liệu bên ngoài vẫn cần xác minh khi có nguồn thật. |
| F03 — Fetch accounting | Đạt trong phạm vi schema | Vector số đếm hợp lệ, tổng sai, boolean, lý do âm/không biết và partition rỗng cho kết quả đúng. Việc khớp số đếm không chứng minh nguồn đã trả đủ dữ liệu. |
| F04 — Trust boundary M1/probe | Đạt trong phạm vi code, chưa có authority thật | Root tự chọn bị chặn. Với root giả lập đúng, hash chưa đăng ký bị chặn, hash đăng ký giả lập qua được. Probe có hash manifest sai vẫn bị chặn sau khi giả lập đăng ký. Hai registry thật đều rỗng. |
| F05 — Provenance spread | Đạt một phần | Có kiểm kỳ, identity, đơn vị, số đếm và median. Vector median chẵn và ID trùng hoạt động. ID khác nhau vẫn có thể đại diện cho cùng timestamp và Bid/Ask, xem F02 mới. |
| F06 — Exporter và evidence | Đạt một phần | CLI với đủ authority từ chối ngày nghỉ tự khai sai evidence trước khi khởi tạo MT5 hoặc ghi file. Kiểm hash riêng cho session, calendar, cost, spec và giữ nguyên manifest khi resume lỗi. PIT giữa exporter/validator còn khác nhau, xem F03 mới. |

## Ma trận phạm vi pipeline

| Hạng mục | Kết quả trong phạm vi offline | Bằng chứng |
|---|---|---|
| Timestamp và phiên | Đạt các vector đã thử | UTC, offset, DST và phiên New York trong suite; ca quote ngoài phiên giữ nguyên ATR D1/M15 và trả partial. |
| Coverage và đóng sớm | Chưa đạt | H2 và phút cuối trước đóng được kiểm trong ca 19:00Z. H1 W=4 và evidence lịch đóng còn lỗi R8-QA-F01/F04. |
| Warm-up và ATR | Đạt các vector đã thử | Đối chiếu 100 D1, 200 M15, prevClose và seed Wilder trong fixture; kiểm riêng quote ngoài phiên. |
| Calendar PIT | Chưa đạt | Validator chặn thời điểm biết sau cutoff, exporter vẫn nhận, xem R8-QA-F03. |
| Chi phí, spec và M1 | Chưa đạt toàn bộ | Evidence lịch sử thiếu trường bị từ chối, registry M1 trống. Spread trùng ID mới có thể qua, xem R8-QA-F02. |
| Dataset integrity và resume | Đạt các ca đã thử | Kiểm hash, partition, accounting và snapshot khi resume bị xung đột hoặc evidence sai. Tính xác thực session còn giới hạn ở R8-QA-F04. |
| Provenance và quyền | Đạt kiểm tra registry trong code | Hash chưa đăng ký và root tự chọn bị chặn; đối chứng dùng registry giả lập. Chưa có quyền M1 hoặc probe thật. |
| CLI | Chưa đạt toàn bộ | CLI từ chối evidence sai khi đủ đầu vào, nhưng preflight còn lệch PIT ở R8-QA-F03. |

## Findings mới

### R8-QA-F01 — P1 · Thiếu coverage cho H1 W=4

`tools/r1_data_validator.py` chỉ thu bucket execution đến `LO+3h` và dùng 180 phút để kiểm, trong khi [Preregistration `3.1.2](../research/R1_PREREGISTRATION.md) khóa lưới W=2/3/4h, gồm H1-G09. Ngày mùa đông 02/01/2025 có LO=08:00Z. QA giữ nguyên H2 M15 và chỉ giữ bốn bucket M5 trong 11:00–12:00Z. Validator trả `SYNTHETIC_VALIDATED_TICKS`, không có lỗi coverage, dù tám bucket M5 của giờ cuối bị thiếu.

Cần đối chiếu coverage với cửa sổ dài nhất của lưới và lịch đóng đã xác minh, cho cả tick và M1. Bổ sung vector mùa hè, biên LO+4h và ca đóng trước khi hết cửa sổ.

### R8-QA-F02 — P1 · Đếm lại một phép đo spread qua ID mới

Trong đường kiểm M1, `_verify_spread_measurements` chỉ dùng `quote_id` để phát hiện trùng. QA lấy bảng hợp lệ giả lập, giữ 30 ID mỗi giờ, rồi đổi timestamp của ba dòng trong mỗi tháng thành cùng thời điểm và giữ nguyên Bid/Ask. Sau khi cập nhật SHA, với quyết định M1 và registry được giả lập hợp lệ, `_verify_cost_authority` vẫn trả đạt cho cả cost và spread. Mỗi giờ chỉ còn 10 tổ hợp timestamp/Bid/Ask khác nhau trong 30 dòng.

Cần xác định định danh phép đo từ nguồn và cách xác minh trình tự gốc, rồi kiểm số mẫu sau khi loại trùng theo quy tắc được duyệt. Các tick thực có thể trùng giá và thời gian, vì vậy cần phân biệt tick độc lập bằng bằng chứng nguồn phù hợp. Hash của bảng do bên gọi lập chưa chứng minh 30 phép đo độc lập.

### R8-QA-F03 — P1 · Exporter và validator áp dụng hai hạn PIT

Với đủ authority, QA đổi duy nhất `known_at_utc` của tin USD HIGH 13:30Z ngày 02/01/2025 thành 13:15Z và cập nhật SHA lịch. Validator trả `BLOCKED_DATA_AUTHORITY` với lỗi cutoff H2 13:00Z. `_verify_export_authorities` vẫn chấp nhận vì chỉ kiểm thời điểm biết không sau giờ sự kiện. Export có thể bắt đầu cho một bộ lịch mà validator sẽ chặn.

Cần dùng chung quy tắc cutoff H1/H2 và chuẩn hóa trường lịch giữa hai đường kiểm tra. Thử các biên bằng cutoff và sau cutoff một đơn vị thời gian, với toàn bộ authority hợp lệ.

### R8-QA-F04 — P0 có điều kiện · Lịch đóng sớm tự khai có thể miễn coverage

`_verify_session_authority` so danh sách/giờ đóng với file evidence và SHA do bên gọi cung cấp. QA tạo bản sao tổng hợp chỉ có ngày và giờ đóng 12:00Z, cập nhật hash và reference manifest, cắt dữ liệu sau 12:00Z rồi thêm quote hợp lệ 11:59Z. Validator trả `SYNTHETIC_VALIDATED_TICKS` và không báo lỗi coverage. File evidence không chứa bằng chứng độc lập về lịch broker cho ngày đó.

Đường broker vẫn cần probe thuộc registry DO, hiện rỗng. QA chưa có quyền hoặc bằng chứng để tái hiện `DATA_READY_REAL_TICKS` với probe thật. Rủi ro phát sinh nếu sau này probe được duyệt cho manifest có lịch đóng tự khai. Cần xác minh lịch đóng từ nguồn broker có thể kiểm chứng độc lập và ràng buộc evidence đó với manifest trước khi miễn coverage. Decision Owner quyết định mức và cách quản lý nguồn.

## Kiểm tra chất lượng test và đối chứng

- Diff R8 tách các test I/O qua `_run_io_test_export` và giả lập cổng authority. Các test này kiểm I/O. QA dùng đường CLI đầy đủ và đối chứng dương trước khi làm sai từng evidence.
- Test CLI ngày nghỉ của R7 chỉ truyền một phần tham số nên có thể dừng vì thiếu authority. Ca mới truyền đủ tham số, giữ hash hợp lệ và kiểm đúng lỗi nội dung ngày nghỉ.
- Một assertion ATR cũ chấp nhận `DATA_PARTIAL` **hoặc** seed không đổi. Ca mới yêu cầu đúng một dòng ngoài phiên, verdict partial và cả seed D1/M15 giữ nguyên.
- Các ca M1 giả lập dùng monkeypatch riêng cho root/registry trong bộ nhớ. Đối chứng dương giúp phân biệt lỗi thiếu quyền với lỗi spread. Không có hash phê duyệt nào được ghi vào registry thật.
- Bốn ca phát hiện lỗi dùng `xfail(strict=True)` với loại lỗi giới hạn. Chạy riêng với `--runxfail` cho bốn lỗi thực và thu được 4 failed trong 10.19s. Khi sửa đúng, XPASS sẽ làm suite thất bại để yêu cầu cập nhật ca kiểm tra.

## Kết quả thực thi và toàn vẹn

- Regression toàn bộ trên bản QA cuối cùng dùng `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/`. Kết quả xem [test evidence](R1-DATA-002-R8_QA_TEST_EVIDENCE.json). Kết quả `121 passed, 4 xfailed in 199.44s`, exit 0. Exit 0 có bốn xfail đã tái hiện, vì vậy QA không đánh giá pipeline đạt.
- CLI exporter được gọi qua `main` với MT5 giả và đủ authority, gồm một lượt dương, bốn lượt làm sai riêng evidence và ca ngày nghỉ tự khai. Test validator CLI synthetic/broker trong suite cũng được chạy.
- [Integrity evidence](R1-DATA-002-R8_QA_INTEGRITY.json) ghi SHA-256, so byte với base, hash blob Git, registry và `git fsck --full --no-dangling`. Hai registry rỗng. Baseline, preset và preregistration không đổi.

| File đóng băng | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

## Bàn giao và giới hạn

- Test độc lập ở [tests/test_r1_data_r8_independent_qa.py](../../tests/test_r1_data_r8_independent_qa.py). Báo cáo, hai file evidence và changelog là các artifact QA.
- Không sửa production, authority nghiên cứu hoặc baseline. Không kết nối MT5 thật, không full acquisition, không cấp phép M1, không chạy DEV/HOLDOUT. MQL5 chỉ nằm trong phạm vi đối chiếu tĩnh, chưa xác nhận compile/runtime.
- Không có dữ liệu hay bằng chứng nguồn broker thật để xác nhận readiness. Giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`. Quyết định đóng finding và nghiệm thu P01 thuộc Decision Owner/Tech Lead.
- Đề nghị xử lý bốn finding, chạy lại regression và giao candidate mới cho QA độc lập. Dừng tại QA verdict.
