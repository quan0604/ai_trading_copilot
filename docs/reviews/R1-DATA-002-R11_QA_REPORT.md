# R1-DATA-002-R11-QA — Báo cáo kiểm toán độc lập cuối P01

**Trạng thái** `READY FOR REVIEW`
**QA verdict** `PASS_WITHIN_REVIEWED_SCOPE`
**Ủy quyền** R1-DO-024 · P01 · P1
**Ngày** 15/12/2026, Asia/Ho_Chi_Minh

QA xác minh R10-QA-F01 đã được khắc phục trong công cụ offline. Bảng spread phải chứa đúng toàn bộ tập sequence của nguồn mẫu đã đăng ký, từng dòng phải khớp timestamp và Bid/Ask, mỗi sequence chỉ được dùng một lần. Các ca chọn mẫu và hoán vị độc lập cho kết quả như mong đợi. Decision Owner giữ quyền quyết định nghiệm thu P01.

## Danh tính và phạm vi

| Mục | Giá trị |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Nhánh | `research/r1-xauusd-quant-to-bot` |
| Worktree | `r1-prereg-lock` |
| Candidate đã khóa | `c133ecdf0421ce716bc9f61bff4828c32cc0d65e` |
| Implementation | `d5ee99e0cc67d46ff1d2e5b4981965b03e2278d0` |
| Base gốc | `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26` |
| Commit bằng chứng QA | `7c2ae4d7ca5394880e168c5b3d28deef5977b9a4` |
| Môi trường | Windows, Python 3.13.1, pytest 8.3.4, Git 2.52.0 |

Phạm vi là kiểm chứng closure R10-QA-F01 và hồi quy liên quan trên candidate. Căn cứ [QA R10](R1-DATA-002-R10_QA_REPORT.md), [remediation R11](R1-DATA-002-R11_REMEDIATION_REPORT.md), [Master Plan](../research/R1_MASTER_IMPLEMENTATION_PLAN.md), [Task Breakdown](../research/R1_TASK_BREAKDOWN.md) và [Preregistration](../research/R1_PREREGISTRATION.md). Kết quả các vòng trước được tổng hợp cùng regression tại candidate.

## Finding và kiểm chứng closure

| Finding | Mức độ ban đầu | Kết quả QA |
|---|---|---|
| R10-QA-F01 | P1 | Đạt trong phạm vi công cụ offline. `_verify_spread_measurements` đối chiếu tập sequence đã dùng với tập nguồn đã đăng ký trước khi kiểm count và median. Các kiểm tra khớp từng dòng và chống dùng lại sequence vẫn hoạt động. |

QA dựng nguồn tổng hợp có hai mức spread 0,25 và 0,75. Đối chứng toàn tập có 60 mẫu mỗi giờ, median 0,5 và được chấp nhận. Test tính lại số đếm và median độc lập, cập nhật hash bảng và cost authority để lỗi đích không bị che bởi lỗi metadata. Giữ nguyên nguồn và registry giả lập khi thử các tập con.

| Ca độc lập | Kết quả |
|---|---|
| Chỉ chọn spread thấp hoặc cao | Cả hai bị chặn do thiếu sequence, dù đủ ít nhất 30 mẫu mỗi giờ |
| Chọn hỗn hợp hoặc bỏ một dòng | Bị chặn do tập sequence không đầy đủ |
| Sequence lạ, thay sequence, dùng lại hoặc trùng trong nguồn | Bị chặn tại kiểm tra sequence |
| Đảo hoặc xáo trộn nguồn và bảng độc lập | Toàn tập vẫn đạt, số mẫu và median giữ nguyên |

[Test độc lập R11](../../tests/test_r1_data_r11_independent_qa.py) dùng dữ liệu và registry giả lập trong thư mục tạm. Đối chứng dương phải đạt trước khi thử từng biến thể âm. Các assertion kiểm tra đúng lỗi sequence và trạng thái cost/spread. [Test R10](../../tests/test_r1_data_r10_independent_qa.py) bỏ dấu xfail cho ca cũ, giữ assertion từ chối tập con. Bảy ca R9 kiểm tra ràng buộc nguồn cũng chạy riêng. Không có finding mới trong phạm vi này.

## Ma trận nghiệm thu cuối P01

| Tiêu chí | Kết quả QA offline | Căn cứ |
|---|---|---|
| F08 · Timestamp, UTC và DST | Đạt các vector đã thử | R6–R9, regression tại candidate kiểm offset, biên ngày và DST |
| F09 · API rỗng, lịch phiên và ngày nghỉ | Đạt các vector đã thử | R7–R9 kiểm ngày nghỉ và đóng sớm có evidence; lịch tự khai bị chặn |
| F10 · Giá và OHLC hợp lệ | Đạt các vector đã thử | Regression kiểm giá thiếu, không hữu hạn, Bid/Ask và OHLC |
| F11 · Coverage, warm-up và ATR | Đạt các vector đã thử | R6–R9 kiểm 100 D1, 200 M15, prevClose, Wilder seed, OHLC ngoài phiên, H1 W=4, H2 và quote thoát trước đóng sớm |
| F12 · Calendar PIT | Đạt các vector đã thử | R8–R9 kiểm cutoff H1/H2 dùng chung giữa exporter và validator, gồm biên mùa đông và mùa hè |
| F13 · Chi phí, spec và spread lịch sử | Đạt kiểm tra cấu trúc | R7–R11 kiểm kỳ, identity, evidence, count và median, ràng buộc toàn tập nguồn spread |
| F14 · Dataset và fetch accounting | Đạt các vector đã thử | R6–R8 kiểm hash, partition, readback và lý do lọc, gồm partition rỗng |
| F15 · Resume và provenance | Đạt các vector đã thử | R6–R9 kiểm xung đột identity và snapshot không đổi khi từ chối |
| F16 · Calendar accounting | Đạt các vector đã thử | Regression kiểm lỗi event/country và đối soát dữ liệu lịch |
| Trust boundary và M1 | Đạt kiểm tra code trong phạm vi offline | R7–R11 kiểm registry, nguồn và quyết định giả lập; bốn registry thật rỗng |
| Exporter và CLI | Đạt các ca đã thử | Regression gồm CLI synthetic, broker thiếu probe bị chặn, authority đầy đủ, PIT và resume |
| Data Readiness thực tế | Chưa nghiệm thu | P02 cần thu thập và xác minh dữ liệu, nguồn, tính đại diện và authority thật |

## Đối chiếu findings các vòng

| Finding trước | Kết quả tại candidate và căn cứ |
|---|---|
| QA-F01 · P0, R7-QA-F01 · P0 | Lịch đóng sớm phải có nguồn trong registry; vẫn kiểm coverage trước giờ đóng và quote thoát. Vector R8/R9 kiểm cả đối chứng dương và âm. |
| QA-F02 · P0 | Quote ngoài phiên không thay đổi OHLC dùng tính ATR; dataset bị chặn khi có dữ liệu ngoài phiên. |
| QA-F03 · P1, R7-QA-F02 · P1 | Evidence phí và spec phải có đủ kỳ, identity và trường giá trị. Regression kiểm các trường bị thiếu hoặc sai. |
| QA-F04 · P1, R7-QA-F03 · P1 | Accounting bắt buộc, số đếm và lý do lọc được đối soát, gồm partition rỗng. |
| QA-F05 · P0 có điều kiện, R7-QA-F04 · P0 có điều kiện, R8-QA-F04 · P0 có điều kiện | Root và registry giới hạn probe, quyết định M1 và lịch phiên. Registry giả lập chỉ tồn tại trong test. |
| QA-F06 · P1, R7-QA-F05 · P1, R8-QA-F02 · P1, R9-QA-F01 · P0 có điều kiện | Nguồn spread phải đăng ký, khớp sequence, timestamp, Bid/Ask và toàn tập; count và median được tính lại. R10/R11 kiểm cả phép đo sai và tập con. |
| QA-F07 · P1, R7-QA-F06 · P1, R8-QA-F03 · P1 | Exporter kiểm authority trước khi ghi và dùng cùng cutoff PIT với validator. |
| R8-QA-F01 · P1 | H1 W=4, DST và đóng sớm được kiểm trên dataset đầy đủ với các ca xóa riêng bucket. |

Các báo cáo [R6](R1-DATA-002-R6_QA_REPORT.md), [R7](R1-DATA-002-R7_QA_REPORT.md), [R8](R1-DATA-002-R8_QA_REPORT.md), [R9](R1-DATA-002-R9_QA_REPORT.md) và [R10](R1-DATA-002-R10_QA_REPORT.md) lưu các ca tái hiện và mức độ gốc. Kết quả trên là xác minh kỹ thuật trong phạm vi offline.
