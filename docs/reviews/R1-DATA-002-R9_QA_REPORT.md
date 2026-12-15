# R1-DATA-002-R9-QA — Báo cáo kiểm toán độc lập có trọng tâm

**Status** `READY FOR REVIEW` · **QA verdict** `REMEDIATION_REQUIRED`

**Ủy quyền** R1-DO-020 · P01 · P0 · 15/12/2026, Asia/Ho_Chi_Minh

R9 đã sửa các kiểm tra H1 W=4, PIT dùng chung và ranh giới registry cho ngoại lệ phiên trong phạm vi đã thử. Một bảng spread có thể được chấp nhận dù phép đo không khớp nguồn đã đăng ký hoặc nguồn không được xác minh. Decision Owner cần xem xét finding này trước khi quyết định nghiệm thu P01.

## Phạm vi và danh tính

| Mục | Giá trị |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Worktree | `r1-prereg-lock` |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Target khóa | `c6ffaec3487df579514b1b9d078aed134bb626ca` |
| Base R9 | `c35e7a3bab99d84804cc4b71540fc0506b3c1d7c` |
| QA evidence SHA | `b9a401f6bac60b5a1222683cf2040b6c23de569e` |
| Môi trường | Windows, Python 3.13.1, Git 2.52.0, pytest, dữ liệu tổng hợp |
| Git ban đầu | Worktree sạch, local và remote cùng trỏ target |

Đã đối chiếu [R8 QA](R1-DATA-002-R8_QA_REPORT.md), [R9 remediation](R1-DATA-002-R9_REMEDIATION_REPORT.md), [Master Plan](../research/R1_MASTER_IMPLEMENTATION_PLAN.md), [Task Breakdown](../research/R1_TASK_BREAKDOWN.md), [Preregistration](../research/R1_PREREGISTRATION.md) và các manifest dữ liệu, lịch, chi phí, symbol. Đã xem diff mã và test từ R8, kiểm toàn vẹn các file đóng băng so với base gốc.

## Ma trận kiểm tra R8-QA-F01–F04

| Finding R8 | Kết quả QA | Đối chứng độc lập |
|---|---|---|
| F01 — H1 W=4 | Đạt trong phạm vi đã thử | Dataset tick đầy đủ có đối chứng dương mùa đông/mùa hè. Xóa riêng M5 ở giờ thứ tư làm validator báo thiếu H1 và giữ H2 đủ. Ca đóng sớm 10:30Z kiểm cả coverage trước đóng và quote phút cuối. Các vector M1/DST của suite cũng chạy. |
| F02 — Spread và định danh nguồn | Đạt một phần | Bản sao timestamp/Bid/Ask không có sequence độc lập bị chặn. Hai phép đo trùng giá/thời gian có hai sequence trong nguồn đăng ký giả lập được nhận, tái dùng sequence bị chặn khi trùng khóa. Phép đo có timestamp riêng vẫn qua khi không khớp nguồn, xem finding mới. |
| F03 — Calendar PIT dùng chung | Đạt trong phạm vi đã thử | Exporter và validator đồng ý tại cutoff và sau cutoff một giây, gồm H2 mùa đông và H1 mùa hè. Có đủ authority, SHA và manifest reference được cập nhật riêng cho lịch. |
| F04 — Session registry | Đạt trong phạm vi đã thử | Ngoại lệ đóng sớm có đối chứng dương với registry giả lập. Xóa hash khỏi registry làm validator và exporter từ chối. Kiểm tra claim/source sai trong suite cũng đạt. Registry thật vẫn rỗng. |

## Finding mới

### R9-QA-F01 — P0 có điều kiện · Spread không ràng buộc mọi phép đo với nguồn được khai

Trong `_verify_spread_measurements`, nguồn chỉ được dùng để phân biệt các dòng trùng khóa timestamp/Bid/Ask. Khi khóa riêng biệt, `independently_identified=False` không tạo lỗi. Nếu hash nguồn chưa đăng ký, file nguồn hỏng hoặc identity sai, tập bản ghi nguồn rỗng và các dòng riêng biệt vẫn được cộng vào số mẫu và median. Không có nguồn cũng có thể qua.

QA dựng đối chứng M1 đầy đủ bằng dữ liệu tổng hợp. Registry quyết định M1 và registry nguồn spread được monkeypatch trong bộ nhớ, nguồn có đủ 690 bản ghi khớp từng sequence. Đối chứng dương qua `_verify_cost_authority`. Mỗi lượt sau chỉ thay một điều kiện, cập nhật SHA của bảng spread khi cần và giữ nguyên các kiểm tra còn lại.

| Ca | Kết quả tại target |
|---|---|
| Đổi Bid và Ask của một dòng, giữ nguyên spread và timestamp | Cost và spread vẫn đạt, dù giá không khớp bản nguồn đã đăng ký |
| Sequence không có trong nguồn | Vẫn đạt |
| Tái dùng sequence của dòng khác có timestamp riêng | Vẫn đạt |
| Bỏ hash khỏi registry hoặc làm hỏng file nguồn | Cả hai lượt vẫn đạt |
| Nguồn được đăng ký giả lập nhưng symbol khác | Vẫn đạt |
| Bỏ cả tham chiếu nguồn và sequence | Vẫn đạt với nguồn chỉ được khai trong bảng |

Bảy ca chạy với `--runxfail` đều thất bại tại assertion từ chối. Đây là kết quả ở hợp đồng cost/M1 với registry giả lập. Registry M1, broker probe và nguồn thật đang rỗng, nên QA chưa xác nhận được một lần `DATA_READY_M1_FALLBACK` với authority thật. Rủi ro P0 có điều kiện xuất hiện khi các quyền độc lập được cấp và bảng sai vẫn được nhận.

Cần xác minh nguồn được đăng ký và identity trước khi dùng cho M1. Mỗi phép đo được tính phải khớp bản ghi nguồn theo sequence, timestamp và Bid/Ask, đồng thời không tái dùng sequence. Nếu nguồn thiếu, sai hash, sai identity hoặc không khớp bất kỳ dòng nào, chặn toàn bộ bảng. Giữ đối chứng dương cho các tick cùng giá/thời gian nhưng có sequence nguồn độc lập.

## Chất lượng assertion và bằng chứng

- Các ca R9 thêm ở [test độc lập](../../tests/test_r1_data_r9_independent_qa.py) dùng đối chứng dương đầy đủ trước khi thay từng điều kiện. Lỗi setup dương dùng `pytest.fail`. Chỉ lỗi nhận sai nguồn được đánh dấu `xfail(strict=True)` với loại exception riêng.
- Test M1 W=4 của producer dùng partition một ngày nên toàn dataset còn thiếu nhiều điều kiện khác. QA bổ sung dataset tick đầy đủ và yêu cầu verdict dương trước khi xóa bucket. Ca M1 của producer kiểm lỗi coverage đích, không chứng minh toàn bộ gate.
- Test duplicate của producer kiểm hai bản ghi trùng khóa có sequence đăng ký. Các dòng còn lại không có sequence nguồn. Ca QA ràng buộc đủ nguồn trong đối chứng rồi thay riêng một điều kiện, giúp phát hiện việc nhận sai nguồn ở dòng có timestamp riêng.
- Kiểm PIT dùng đầu vào exporter đầy đủ và cập nhật hash lịch cùng reference manifest. Kiểm session với registry giả lập có đối chứng dương và âm. Không ghi hash phê duyệt thật vào source.

## Kết quả thực thi và toàn vẹn

- Regression toàn bộ dùng `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/`. Kết quả **144 passed, 7 xfailed in 247.27s**. Xem [test evidence](R1-DATA-002-R9_QA_TEST_EVIDENCE.json).
- Chạy riêng bảy ca với `--runxfail`, tất cả thất bại đúng tại assertion nhận sai nguồn. Exit 0 của suite có xfail nghiêm ngặt không chứng minh pipeline đạt.
- [Integrity evidence](R1-DATA-002-R9_QA_INTEGRITY.json) ghi SHA-256 của file đóng băng, so với base, hash blob Git, bốn registry và kết quả `git fsck --full --no-dangling`.
- Bốn registry broker probe, quyết định M1, session và nguồn spread đều rỗng. Baseline Pine, EA, preset và Preregistration không đổi so với base gốc.

| File đóng băng | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

## Bàn giao và giới hạn

- Artifact gồm báo cáo này, test độc lập, test evidence, integrity evidence và changelog.
- Không sửa production hoặc research authority. Không kết nối MT5 thật, không tạo authority thật, không cấp phép M1, không full acquisition và không chạy DEV/HOLDOUT. MQL5 chưa được xác nhận compile/runtime.
- Data Readiness giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`. Quyết định đóng finding và nghiệm thu P01 thuộc Decision Owner/Tech Lead.
- Đề nghị xử lý R9-QA-F01, chạy regression và giao candidate mới cho QA độc lập. Dừng tại QA verdict.
