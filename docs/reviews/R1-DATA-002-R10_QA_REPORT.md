# R1-DATA-002-R10-QA — Báo cáo kiểm toán đóng finding

**Status** `READY FOR REVIEW` · **QA verdict** `REMEDIATION_REQUIRED`

**Ủy quyền** R1-DO-022 · P01 · P0 · 15/12/2026, Asia/Ho_Chi_Minh

Bảy ca R9-QA-F01 đã chuyển sang đạt. QA phát hiện thêm một trường hợp chọn mẫu spread có thể làm sai median dù từng dòng được đối chiếu với nguồn đã đăng ký. Decision Owner cần xem xét bằng chứng này khi quyết định nghiệm thu P01.

## Phạm vi và danh tính

| Mục | Giá trị |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Worktree | `r1-prereg-lock` |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Target khóa | `163610c4dd5f0c872bd93b546bea9f84266dfd82` |
| Implementation | `e19d1a7d3f4179eeec6130f2cf24cda07d86797f` |
| QA evidence SHA | `15be77db6360e812b2379f2fceadad414aea2dd7` |
| Môi trường | Windows, Python 3.13.1, Git 2.52.0, pytest, dữ liệu tổng hợp |
| Git ban đầu | Worktree sạch, local và remote cùng trỏ target |

Đã đối chiếu [R9 QA](R1-DATA-002-R9_QA_REPORT.md), [R10 remediation](R1-DATA-002-R10_REMEDIATION_REPORT.md), diff mã/test và bảy ca R9. Phạm vi tập trung vào spread, các finding đã kiểm ở lượt trước và regression. Không thực hiện acquisition hoặc kiểm định chiến lược.

## Kiểm chứng R9-QA-F01

| Ca R9 | Kết quả tại target | Bằng chứng |
|---|---|---|
| Bid/Ask sai so với nguồn | Đạt | Từ chối dòng có giá lệch dù spread không đổi |
| Sequence không tồn tại | Đạt | Từ chối đúng lỗi nguồn |
| Tái dùng sequence | Đạt | Từ chối cả khi timestamp riêng |
| Hash nguồn chưa đăng ký | Đạt | Từ chối registry |
| File nguồn hỏng | Đạt | Từ chối hash |
| Identity nguồn sai | Đạt | Từ chối symbol sai |
| Thiếu nguồn và sequence | Đạt | Từ chối nguồn thiếu |

Các ca chạy với đối chứng M1 và nguồn giả lập đã đăng ký. Đối chứng dương phải qua trước khi thay đổi từng điều kiện. Test R9 tại target giữ nguyên nội dung assertion và bỏ dấu `xfail`. Đã chạy riêng cả bảy ca và đạt 7 passed.

Test độc lập R10 kiểm timestamp, Bid, Ask, kiểu boolean, NaN và sequence rỗng. Vector median 30 mẫu có hai mức spread cho kết quả 0,5, sau đó thử riêng median sai và số đếm sai. Test có đối chứng nguồn đầy đủ và cập nhật hash cho các artifact tổng hợp.

## Finding mới

### R10-QA-F01 — P1 · Chưa ràng buộc cách chọn mẫu spread

`_verify_spread_measurements` xác minh từng dòng được chọn có sequence, timestamp và Bid/Ask khớp nguồn đã đăng ký. Hàm tính số mẫu và median từ các dòng trong bảng do bên gọi cung cấp. Hàm chưa kiểm tập dòng đó có tuân thủ cách chọn mẫu đã được phê duyệt hoặc đại diện cho nguồn.

QA tạo nguồn tổng hợp có 60 phép đo mỗi giờ, gồm 30 spread 0,25 và 30 spread 0,75. Nguồn có đủ 10 tháng và các giờ yêu cầu. Đối chứng dùng cả 60 dòng, median 0,5, được chấp nhận. Giữ nguyên SHA nguồn và registry giả lập, QA chỉ chọn 30 dòng có spread 0,25, cập nhật số đếm và median của bảng cùng cost authority. `_verify_cost_authority` vẫn trả đạt cho cost và spread. Median nguồn là 0,5, median bảng là 0,25.

[R1-AMB-005](../research/R1_PREREG_DECISIONS.md) yêu cầu tối thiểu 30 mẫu hợp lệ mỗi giờ và chặn nguồn không đủ đại diện. Ca này cho thấy việc khớp từng dòng và đạt ngưỡng số lượng chưa chứng minh tính đại diện của tập mẫu. Nếu nguồn được duyệt là tập mẫu đầy đủ, cần đối soát toàn tập. Nếu nguồn là dữ liệu thô, cần quy tắc chọn mẫu xác định và được phê duyệt trước, kèm đối soát tập đã chọn. Decision Owner quyết định cách xác nhận quy tắc phù hợp.

Đây là rủi ro có điều kiện cho M1. Registry thật vẫn rỗng. QA chỉ tái hiện ở hợp đồng cost với registry giả lập, chưa xác nhận một trạng thái `DATA_READY_M1_FALLBACK` với authority thật.

## Ma trận nghiệm thu P01

| Hạng mục | Kết quả QA | Cơ sở |
|---|---|---|
| Timestamp, phiên và DST | Đạt trong phạm vi offline | Kết quả R8/R9 và regression tại target |
| H1 W=4, H2 và đóng sớm | Đạt các ca đã thử | Vector R9 mùa đông, mùa hè và phiên đóng sớm; regression tại target |
| Warm-up, prevClose, ATR | Đạt các ca đã thử | Vector R6–R9 trong regression, gồm OHLC ngoài phiên |
| Calendar PIT | Đạt các ca đã thử | Exporter và validator cùng kiểm cutoff H1/H2 trong suite |
| Chi phí và symbol lịch sử | Đạt kiểm tra cấu trúc | Evidence sai kỳ/identity bị chặn trong regression, nguồn thật chưa có |
| Spread M1 | Chưa đạt toàn bộ | Bảy ca R9 đạt, còn rủi ro chọn mẫu R10-QA-F01 |
| Dataset, accounting và resume | Đạt các ca đã thử | Hash, partition, fetch accounting và resume trong regression |
| Session, broker và M1 trust | Đạt kiểm tra code trong phạm vi đã thử | Registry giả lập dùng trong test, bốn registry thật rỗng |
| Data Readiness thực tế | Chưa nghiệm thu | Chưa có dữ liệu và authority thật, Decision Owner giữ quyền quyết định |

## Kiểm thử và toàn vẹn

- Regression toàn bộ dùng `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/`. Kết quả **158 passed, 1 xfailed in 220.67s**. Xem [test evidence](R1-DATA-002-R10_QA_TEST_EVIDENCE.json).
- Ca chọn mẫu chạy riêng với `--runxfail` và thất bại tại assertion nhận sai tập mẫu. Test dùng `xfail(strict=True)` với exception riêng, nên lỗi setup hoặc đối chứng dương không bị che.
- [Integrity evidence](R1-DATA-002-R10_QA_INTEGRITY.json) xác nhận SHA-256 baseline Pine, EA, preset và Preregistration khớp base gốc. Bốn registry broker probe, M1 decision, session và spread source đều rỗng. `git fsck --full --no-dangling` sạch.

| File đóng băng | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

## Bàn giao và giới hạn

- [Test độc lập](../../tests/test_r1_data_r10_independent_qa.py) dùng dữ liệu và registry giả lập trong thư mục tạm. Báo cáo và hai file evidence được ghi hash trong changelog.
- Không sửa production hoặc research authority. Không tạo authority thật, không cấp phép M1, không full acquisition, không mở Data Readiness Gate hoặc DEV/HOLDOUT.
- Đề nghị Decision Owner xem xét R10-QA-F01 và cách xác nhận tập mẫu đại diện trước khi quyết định P01. Data Readiness giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`. Dừng tại QA verdict.
