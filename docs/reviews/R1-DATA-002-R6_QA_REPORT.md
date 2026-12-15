# R1-DATA-002-R6-QA — Báo cáo kiểm toán dữ liệu độc lập

**Status** `READY FOR REVIEW` · **Verdict** `REMEDIATION_REQUIRED`  
**Ủy quyền** R1-DO-014 · P01 · P0 · 15/12/2026 (Asia/Ho_Chi_Minh)

Candidate chưa đủ điều kiện chuyển sang thu thập đầy đủ. Ca tổng hợp tái hiện việc bỏ qua cửa sổ DEV bằng khai báo đóng sớm chưa được chứng minh và việc tick trong giờ nghỉ làm sai ATR D1. Bằng chứng chi phí, đối soát số dòng và ranh giới thẩm quyền còn thiếu kiểm tra. Chuyển Decision Owner và Tech Lead xem xét các phát hiện dưới đây. Data Readiness thực tế vẫn `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`.

## Phạm vi và bằng chứng

| Mục | Giá trị |
|---|---|
| Workspace | Worktree `r1-prereg-lock` |
| Remote | `https://github.com/quan0604/ai_trading_copilot.git` |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Original base | `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26` |
| Target đã khóa | `f3e73a4e64ce90d2af42b118bb506a37519a1c23` |
| QA evidence commit | `dfbf31498e81f2d7d2fea677b3dcf5d94687da03` |
| Môi trường | Windows, Python 3.13, pytest, Git. MT5 không được kết nối |
| Git status khi bắt đầu | Sạch, local và remote cùng trỏ target |
| Git status khi lập báo cáo | Chỉ còn báo cáo và changelog chờ commit; production giữ nguyên |

Đã đọc Master Implementation Plan, Task Breakdown, Preregistration, quyết định, bốn manifest và báo cáo R1–R6. Đã kiểm tra diff từ base đến target, quan hệ tổ tiên Git và mã exporter, validator, MQL5. QA tạo bộ dữ liệu tổng hợp riêng theo phiên NY và vector ATR, kiểm tra CLI bằng subprocess. Các phép thử lỗi dùng dữ liệu tổng hợp, không kết nối MT5 và không chạy thu thập. SHA ở bảng trên là target và commit chứa test cùng bằng chứng, báo cáo này được commit sau để tránh tự tham chiếu.

## Phát hiện cần Decision Owner xem xét

| ID | Mức độ đề xuất | Bằng chứng và tác động | Hướng xử lý đề nghị |
|---|---|---|---|
| QA-F01 | P0 | `_verify_session_authority` chỉ so danh sách ngày nghỉ với evidence. `early_close_days`, `early_close_times` và giờ mở/đóng không được ràng buộc. Gắn ngày 02/01/2025 là đóng sớm, xóa dữ liệu 12:00–17:00 và quote 20:00 vẫn nhận `SYNTHETIC_VALIDATED_TICKS`. | Ràng buộc lịch phiên, ngày và giờ đóng sớm với evidence theo symbol và kỳ. Tính độ phủ đến giờ đóng đã xác minh, kiểm quote thoát trước đóng theo đặc tả. Từ chối lịch thiếu hoặc mâu thuẫn. |
| QA-F02 | P0 | Tick 17:30 NY trong giờ nghỉ ngày 30/12/2024 được đưa vào OHLC D1 của ngày tiếp theo. ATR seed từ khoảng `0.6` thành `500.5571428571428`, dataset vẫn được chấp nhận. | Xác thực giờ phiên trước khi tổng hợp, xử lý tick ngoài phiên theo quy tắc có bằng chứng, kiểm tra cả D1 và M15. Giữ nguyên dữ liệu nguồn để điều tra. |
| QA-F03 | P1 | Bằng chứng phí ghi kỳ 2026 vẫn đạt khi authority tự khai kỳ 2025 và giá trị số trùng. Kiểm tra giá trị nhưng bỏ qua kỳ và identity trong file evidence. | Đối chiếu kỳ hiệu lực, symbol, nguồn và giá trị của bằng chứng lịch sử với authority. Áp dụng tương tự cho contract. |
| QA-F04 | P1 | Manifest có `fetched_count=1`, `filtered_out_count=0` dù số dòng thực lớn hơn vẫn qua validator. | Đối soát fetch, filter, lý do và readback khi nghiệm thu manifest, gồm trạng thái rỗng. Xác định chính sách cho manifest cũ. |
| QA-F05 | P0 có điều kiện | Khi bên tạo dữ liệu cũng chọn được `trusted_authority_root`, một thư mục khác chứa probe tự tạo với hash đúng đủ để trả `DATA_READY_REAL_TICKS` và `BROKER_EVIDENCE_VERIFIED`. Phép thử giả định bên đó kiểm soát thư mục được CLI nhận là tin cậy. Hash và trường tự khai không chứng minh nguồn broker. | Decision Owner xác định và bảo vệ nguồn thẩm quyền độc lập ngoài quyền ghi của bên tạo dữ liệu. Ràng buộc cấu hình root và bằng chứng phê duyệt vào quy trình tin cậy, kiểm tra quyền và nguồn trước khi mở gate. Nếu root đã được bảo vệ bên ngoài, cung cấp bằng chứng kiểm soát đó. |
| QA-F06 | P1 | Với quyết định M1 tổng hợp hợp lệ về mặt trường dữ liệu, chỉ khai 30 mẫu mỗi giờ là đủ để `_verify_cost_authority` trả đạt dù không có file spread nguồn. | Kiểm tra hash và nguồn mẫu spread, khoảng thời gian, symbol, đơn vị và số mẫu thực theo giờ. Giữ yêu cầu DO phê duyệt M1 riêng. |
| QA-F07 | P1 | CLI exporter không nhận `authority_refs` hoặc lịch nghỉ đã xác minh. Chạy `main` với MT5 giả lập cho kết quả refs rỗng, ngày rỗng thành `EMPTY_UNVERIFIED`, exit 2. Validator bắt buộc có refs nên đầu ra CLI chưa đủ hợp đồng đầu vào. | Cung cấp cách đưa authority đã xác minh vào exporter và kiểm đối chiếu với manifest trước khi nghiệm thu. Không tự suy lịch nghỉ. |

Mức P0/P1 là đề xuất QA để phân loại. Các finding R1–R6 vẫn chờ Tech Lead/Decision Owner quyết định đóng. Không có ủy quyền M1 phát sinh từ các test giả lập.

## Ma trận đối chiếu remediation

`Có cơ chế` nghĩa là đã đọc mã và có regression của producer hoặc kiểm tra QA liên quan. `Chưa đạt` chỉ ra phần còn lỗi. Không dòng nào là quyết định đóng finding của QA.

| Finding gốc | Kết quả kiểm toán tại target | Căn cứ |
|---|---|---|
| R1 F08 | Có cơ chế, UTC Python và guard offset | Regression timestamp, vector UTC không đổi offset |
| R1 F09 | Chưa đạt toàn bộ | Phân biệt lỗi/rỗng có trong mã, lịch đóng sớm chưa có evidence QA-F01 |
| R1 F10 | Có cơ chế | Regression giá không hữu hạn, spread và OHLC |
| R1 F11 | Chưa đạt | Kiểm bucket và seed có, tick ngoài phiên và miễn cửa sổ làm sai kết quả QA-F01/F02 |
| R1 F12 | Có cơ chế, giới hạn nguồn | PIT và hash CSV được kiểm, vector biên H1/H2 đạt. Tính xác thực nguồn lịch vẫn cần bằng chứng độc lập |
| R1 F13, PLAN-F03 | Chưa đạt | QA-F03/F06, guard identity và giá trị số có trong mã |
| R1 F14 | Chưa đạt | Exporter có readback, validator bỏ qua đối soát fetch QA-F04 |
| R1 F15 | Có cơ chế | Regression resume và test độc lập kiểm bytes manifest khi identity xung đột |
| R1 F16, PLAN-F01/02/04 | Có cơ chế tĩnh | MQL5 có kiểm lỗi ghi/lookup và DST, kiểm path và ignore. Compile/runtime chưa kiểm chứng |
| R2 F01 | Có cơ chế | Vector UTC và regression query UTC |
| R2 F02 | Chưa đạt | QA-F01/F02 ảnh hưởng độ phủ và seed |
| R2 F03 | Có cơ chế | Regression PIT và vector biên đóng |
| R2 F04 | Chưa đạt | QA-F03/F05/F06 ảnh hưởng bằng chứng phí và M1 |
| R2 F05 | Có cơ chế, còn giới hạn | Kiểm identity, bounds và partition có, lịch phiên chưa đủ QA-F01 |
| R2 F06 | Có cơ chế tĩnh | Guard Demo, symbol, company, currency và DST. Chưa compile MQL5 |
| R2 F07 | Có cơ chế | CLI validator synthetic và broker thiếu probe được chạy độc lập, exporter qua regression mock |
| R2 F08 | Có cơ chế | Kiểm xung đột identity trước ghi, test bytes độc lập đạt |
| R3 F01 | Có cơ chế | Regression lưới phút M1, chưa xác minh nguồn M1 thật |
| R3 F02 | Chưa đạt toàn bộ | Neo prevClose và ngày warm-up có, OHLC ngoài phiên làm sai seed QA-F02 |
| R3 F03 | Có cơ chế | Kiểm known_at, ngày không có tin và hash trong regression, vector biên độc lập |
| R3 F04 | Chưa đạt toàn bộ | Hash và đường dẫn có, nguồn phí và phê duyệt còn giới hạn QA-F03/F05 |
| R3 F05 | Có cơ chế tĩnh | MQL5 bỏ dòng mơ hồ, xóa file khi lỗi; runtime chưa xác minh |
| R3 F06 | Chưa đạt toàn bộ | Bounds và refs có, ranh giới nguồn còn QA-F05 |
| R4 F01 | Chưa đạt theo mô hình bên tạo dữ liệu chọn root | Synthetic mode tách riêng, QA-F05 tái hiện nhãn broker giả |
| R4 F02 | Có cơ chế | Hash và nội dung ngày không có tin được so trong mã và regression |
| R4 F03 | Chưa đạt | Bucket theo phiên NY có, dữ liệu ngoài phiên và giờ phiên chưa được ràng buộc QA-F01/F02 |
| R4 F04 | Có cơ chế giới hạn | Chặn decision nằm trong dataset, chưa xác thực root do caller chọn QA-F05 |
| R4 F05 | Chưa đạt toàn bộ | So refs và một phần nội dung có, thiếu kiểm tra kỳ evidence QA-F03 |
| R5 F01 | Chưa đạt theo mô hình đe dọa | Hash manifest và partition khớp nhưng probe tự tạo vẫn qua QA-F05 |
| R5 F02 | Có cơ chế | CLI synthetic trả 0, broker thiếu probe trả 1 trong test độc lập |
| R5 F03 | Có cơ chế | Vector độc lập tại biên H1/H2 đúng và muộn 1 giây đạt |
| R5 F04 | Chưa đạt toàn bộ | Đủ bucket không ngăn OHLC ngoài phiên và lịch giả QA-F01/F02 |
| R5 F05 | Chưa đạt theo mô hình bên tạo dữ liệu chọn root | Kiểm trường quyết định và vị trí có, nguồn phê duyệt chưa được xác thực QA-F05 |
| R6 F01 | Chưa đạt | Vector NY mùa đông, hè, tuần chuyển DST đạt, lịch đóng sớm và OHLC còn lỗi QA-F01/F02 |
| R6 F02 | Có cơ chế | Vector biên đóng H1 và H2, gồm lệch 1 giây, đạt |

## Ma trận Data Gate

| Tiêu chí | Kết quả | Bằng chứng hoặc giới hạn |
|---|---|---|
| DR01 identity | Chưa đạt | So metadata có, provenance còn QA-F05 |
| DR02 UTC | PASS trong phạm vi offline | Vector UTC, DST và regression |
| DR03 hash/count | Chưa đạt | Hash/readback có, thiếu fetch reconciliation QA-F04 |
| DR04 integrity | Chưa đạt | Giá và thứ tự được kiểm, tick ngoài phiên QA-F02 |
| DR05 coverage | Chưa đạt | Có thể bỏ qua H2 và exit bằng early close giả QA-F01 |
| DR06 100 D1 | Chưa đạt | Vector biên đúng, nguồn OHLC chưa sạch QA-F02 |
| DR07 200 M15 | Chưa đạt toàn bộ | Có kiểm số bucket, tick ngoài phiên chưa bị ràng buộc |
| DR08 prevClose/seed | Chưa đạt | ATR bị nhiễm QA-F02 |
| DR09 PIT | PASS với vector đã thử | Biên đóng và muộn 1 giây đạt. Chưa có lịch thực chứng minh PIT |
| DR10 phí | Chưa đạt | QA-F03 |
| DR11 contract | Chưa đạt xác minh | Evidence thật năm 2025 chưa có, cần ràng buộc identity/kỳ |
| DR12 spread M1 | Chưa đạt | QA-F06 |
| DR13 mode duy nhất | Có cơ chế offline | Regression theo mode, chưa có dataset thật |
| DR14 cửa sổ parity | Chưa nghiệm thu | Chưa có coverage thực để khóa cửa sổ |
| DR15 QA độc lập | Đã thực hiện review | Verdict yêu cầu sửa, chưa đạt gate |

## Kiểm thử và giới hạn

- Regression producer trước khi thêm QA đạt `65 passed`, exit 0. Lượt toàn bộ sau khi thêm QA đạt `78 passed, 8 xfailed`, exit 0. Tám ca `xfail(strict=True)` ghi nhận lỗi đang tồn tại và sẽ báo XPASS nếu hành vi được sửa. Trước khi đánh dấu, các ca đã được chạy và tái hiện thất bại. Xem [bằng chứng chạy](R1-DATA-002-R6_QA_TEST_EVIDENCE.json) và [test độc lập](../../tests/test_r1_data_r6_independent_qa.py).
- CLI validator được chạy với fixture tổng hợp, trả 0 cho synthetic và 1 cho broker thiếu probe. Ca giả mạo root sử dụng API validator với dữ liệu tổng hợp. Cảnh báo dọn thư mục tạm của pytest trên Windows xuất hiện sau khi test kết thúc.
- Kiểm tra riêng `main` của exporter với client giả lập và một ngày rỗng trả exit 2, `EMPTY_UNVERIFIED`, `authority_refs={}`. QA-F07 là quan sát qua CLI và mã nguồn, chưa có test hồi quy riêng.
- SHA-256 baseline và preregistration khớp nguồn khóa. Không có diff của baseline, configs hoặc preregistration từ base đến target. Không sửa production. Kiểm tra ignore cho CSV, XLSX, HTM, log, EX4/EX5 và ngoại lệ fixture đã thực hiện.
- MQL5 chỉ được review tĩnh. Compile, chạy lịch thực và thu thập tick/M1 do PO thực hiện khi được cấp phép. Chưa xác minh dữ liệu broker, lịch PIT, phí, contract hay nguồn spread thực. Chưa mở DEV/HOLDOUT và chưa cấp phép M1.

| File tại QA evidence commit | SHA-256 blob Git |
|---|---|
| `tests/test_r1_data_r6_independent_qa.py` | `4126e56b1f8e250cd0bca1f4ec543158bfb43f9af75a849b0a38025fb3e40f02` |
| `docs/reviews/R1-DATA-002-R6_QA_TEST_EVIDENCE.json` | `d8644d9009fe4b8abd97f79c16b98f2a199ce61bc75970d55938396ea78f50aa` |
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

Đề nghị Tech Lead giao sửa các mục trên, sau đó yêu cầu QA độc lập chạy lại vector và regression tại SHA mới. Giữ khóa P02 và các pha sau cho tới khi có quyết định bằng văn bản. Dừng tại bàn giao báo cáo này.
