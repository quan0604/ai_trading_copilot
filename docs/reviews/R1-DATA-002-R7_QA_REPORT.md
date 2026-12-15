# R1-DATA-002-R7-QA — Báo cáo tái kiểm toán độc lập

**Status** `READY FOR REVIEW` · **Verdict** `REMEDIATION_REQUIRED`

**Ủy quyền** R1-DO-016 · P01 · P0 · 15/12/2026 (Asia/Ho_Chi_Minh)

R7 sửa được một số kiểm tra của R6, nhưng các ca đối nghịch vẫn cho phép dữ liệu thiếu hoặc bằng chứng không đủ điều kiện đi qua validator. Ngày đóng sớm có thể bỏ qua toàn bộ kiểm tra H2 và quote thoát dù thời điểm đóng là 19:00Z. Quyết định M1 và bảng spread vẫn có thể được chấp nhận từ nguồn do bên tạo dữ liệu tự lập. Đề nghị Decision Owner và Tech Lead xem xét các finding dưới đây trước khi nghiệm thu P01.

## Phạm vi

| Mục | Giá trị |
|---|---|
| Workspace | Worktree `r1-prereg-lock` |
| Remote | `https://github.com/quan0604/ai_trading_copilot.git` |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Base R7 | `10b3fecf58e77ed6c0fcfbfc442d5747f737d2b2` |
| Target | `faecc3ac7197615102087ac5c9f64ae3148778ff` |
| Implementation | `e24e3b78480e38e833520700238cd97b640ae236` |
| QA evidence commit | `e9861b33a22ea6205eb2e5dd5e979324c7b4967e` |
| Môi trường | Windows, Python 3.13, pytest và Git. Không kết nối MT5 |
| Git status khi lập báo cáo | Chỉ còn báo cáo chờ commit sau commit bằng chứng |

Đã đối chiếu báo cáo QA R6, remediation R7, Master Plan, Task Breakdown, Preregistration, manifest và diff tại target. Worktree ban đầu sạch, local và remote cùng trỏ target. QA dùng fixture tổng hợp độc lập từ lượt R6, bổ sung ca kiểm tra riêng cho R7. Các trường hợp M1 dùng quyết định giả trong thư mục tạm và không cấp phép M1.

## Ma trận QA-F01–F07 của R6

| Finding R6 | Kết quả tại target | Bằng chứng |
|---|---|---|
| QA-F01 | Chưa đạt | Giờ và ngày đóng sớm đã so với file evidence, nhưng ngày 19:00Z vẫn được miễn toàn bộ H2 và exit. Ca xóa 12:00–17:00 và dữ liệu từ 19:00 vẫn trả synthetic validated. Xem R7-QA-F01 |
| QA-F02 | PASS trong phạm vi offline | Ca tick 17:30 NY của R6 đạt. Mã loại row ngoài phiên khỏi OHLC và chặn verdict khi có row đó |
| QA-F03 | Chưa đạt toàn bộ | Evidence ghi sai kỳ bị chặn trong regression. Nếu bỏ kỳ và identity khỏi file phí, hoặc chỉ ghi symbol và period trong file contract, helper vẫn trả đạt. Xem R7-QA-F02 |
| QA-F04 | Chưa đạt toàn bộ | Số đếm sai khi có khai báo bị chặn. Có thể bỏ toàn bộ accounting hoặc dùng lý do lọc âm và không được nhận diện. Xem R7-QA-F03 |
| QA-F05 | PASS cho probe giả, chưa đạt toàn bộ cho M1 | Root và registry probe chặn probe tự tạo trong ca R6. Đường kiểm tra quyết định M1 vẫn nhận root tùy ý. Registry probe hiện rỗng, chưa có bằng chứng broker được phê duyệt để kiểm đường dương. Xem R7-QA-F04 |
| QA-F06 | Chưa đạt | Có hash và kiểm symbol/unit, nhưng period bất kỳ và số đếm không có giá trị spread vẫn được nhận. Xem R7-QA-F05 |
| QA-F07 | Chưa đạt toàn bộ | CLI đã nhận bốn tham số authority, nhưng dùng ngày nghỉ và hash tự khai mà chưa kiểm evidence trước khi export. Xem R7-QA-F06 |

## Phát hiện mới

| ID | Mức đề xuất | Tái hiện và tác động | Hướng xử lý |
|---|---|---|---|
| R7-QA-F01 | P0 | Nhập lịch đóng 19:00Z ngày 02/01/2025 với evidence khớp, xóa H2 và dữ liệu từ 19:00Z. Validator trả `SYNTHETIC_VALIDATED_TICKS`, không ghi lỗi coverage. Nhánh kiểm tra bỏ H2 và exit cho mọi ngày `early_close_days` tại dòng 1265–1270. | Tính các bucket phải có trước giờ đóng và kiểm quote thoát trong phút cuối trước đóng nếu đóng trước 20:00Z. Không miễn cả cửa sổ theo ngày. |
| R7-QA-F02 | P1 | File phí chỉ có bốn số, không có kỳ hoặc symbol, vẫn đạt. File contract chỉ có symbol và period vẫn đạt dù thiếu thông số. Các trường evidence ở dòng 476 và 535 chỉ được so nếu tồn tại. | Bắt buộc các trường chứng minh kỳ, identity và thông số cho từng loại evidence. Từ chối file thiếu trường hoặc sai nguồn. |
| R7-QA-F03 | P1 | Fixture không có fetched/filtered vẫn đạt. `filter_reasons={invented_reason: 2, out_of_bounds: -1}` cũng đạt khi tổng bằng 1. Kiểm tra chỉ chạy khi có trường và chỉ cộng số nguyên. | Bắt buộc accounting theo schema đã khóa, kiểm lý do cho phép và số đếm không âm, đối soát cả partition rỗng. |
| R7-QA-F04 | P0 có điều kiện | `_verify_cost_authority` chấp nhận quyết định M1 do bên tạo dữ liệu ghi ở root riêng, có đủ trường tự khai. Probe broker hiện bị khóa bằng registry rỗng, nên chưa tái hiện `DATA_READY_M1_FALLBACK` trên target. Rủi ro xuất hiện khi có probe được duyệt mà đường quyết định M1 vẫn dùng root tùy ý. | Ràng buộc quyết định M1 với root và bằng chứng DO phê duyệt độc lập, tương đương kiểm tra probe. Không thêm quyết định giả vào authority nghiên cứu. |
| R7-QA-F05 | P1 | Bảng spread `period=2024` và 30 mẫu mỗi giờ vẫn được nhận. Một bảng chỉ có nhãn 2026 và số đếm, thiếu median hoặc nguồn quote, cũng được nhận. | Kiểm kỳ 2026, giá trị và đơn vị từng giờ, nguồn mẫu và khả năng tái lập số đếm/median. Giữ riêng quyết định DO cho M1. |
| R7-QA-F06 | P1 | CLI với session JSON có ngày nghỉ tự khai, SHA giả và evidence không tồn tại, client giả trả rỗng, ghi `EMPTY_HOLIDAY` và trả exit 0. `main` lấy các trường tại dòng 804–821 mà chưa kiểm evidence. | Kiểm authority và hash trước khi ghi hoặc resume. Từ chối ngày nghỉ chưa chứng minh và trả mã lỗi khác 0. |

Các mức độ là đề xuất QA. P0 có điều kiện phụ thuộc việc cấp probe hợp lệ sau này. Decision Owner và Tech Lead quyết định đóng finding và phạm vi sửa.

## Kiểm thử và giới hạn

- Lệnh `python -B -m pytest -q -r xX -p no:cacheprovider tests/` trả exit 0 với `87 passed, 9 xfailed in 235.82s`. Cảnh báo dọn thư mục tạm pytest trên Windows xuất hiện khi kết thúc. Xem [bằng chứng](R1-DATA-002-R7_QA_TEST_EVIDENCE.json) và [test độc lập](../../tests/test_r1_data_r7_independent_qa.py).
- Chín ca mới dùng `xfail(strict=True)` để giữ ca tái hiện lỗi trong regression. Tám ca đã chạy trước khi đánh dấu và đều thất bại theo kỳ vọng của QA. Ca spread bổ sung kiểm riêng bảng có nhãn 2026 nhưng không có số đo.
- Các ca R6 đã chuyển sang PASS trong suite. Test R7 dùng bản sao tổng hợp, khôi phục file sau mỗi phép biến đổi. Không chạy lệnh giao dịch hay thu thập dữ liệu thật.
- SHA baseline, preset và preregistration được tính lại và so byte với R6. Không có diff từ R6 đến target cho các file này.
- MQL5 chỉ được kiểm tra tĩnh. Chưa có compile/runtime MT5 Demo, lịch PIT, phí, contract hoặc spread thật năm 2025/2026 để xác nhận. Registry probe trống giữ broker gate khóa.
- Data Readiness vẫn `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`. Chưa mở DEV/HOLDOUT, chưa cấp phép M1 và chưa nghiệm thu P01.

| File | SHA-256 blob Git |
|---|---|
| `tests/test_r1_data_r7_independent_qa.py` | `68798146288b64f6890fa5cdeee41bd6d36a0db637a537146e37b12476c8d59e` |
| `docs/reviews/R1-DATA-002-R7_QA_TEST_EVIDENCE.json` | `8fa74579a914bf2bdd7badee5da621866206125faa1b9dbb99a3b17b9cc3ecfd` |
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

Đề nghị Decision Owner quyết định remediation tiếp theo. Dừng tại QA verdict này.
