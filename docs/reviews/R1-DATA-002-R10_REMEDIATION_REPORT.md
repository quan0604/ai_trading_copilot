# R1-DATA-002-R10 — Strict Spread Source Binding

**Trạng thái** `READY FOR REVIEW` · R1-DO-021 · P01 / P0

**Ngày** 15/12/2026, Asia/Ho_Chi_Minh

## Bàn giao

| Mục | Giá trị |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Workspace | `r1-prereg-lock` |
| Environment | Windows, Python 3.13.1, pytest, dữ liệu tổng hợp |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Base HEAD | `57073004a92c7693ff6b258cf6fd74f4b606977d` |
| Implementation SHA | `e19d1a7d3f4179eeec6130f2cf24cda07d86797f` |
| Remote SHA | Xác minh bằng `git ls-remote` sau khi đẩy commit bàn giao |

## Xử lý finding

**R9-QA-F01** — `_verify_spread_measurements` yêu cầu SHA nguồn thuộc registry do DO phê duyệt và file nguồn khớp hash tại trust boundary. Identity của nguồn phải khớp symbol, server và source đã khai. Mỗi phép đo phải khớp sequence, timestamp, Bid và Ask của bản ghi nguồn. Sequence chỉ được dùng một lần. Bất kỳ lỗi nào đều làm bảng bị từ chối.

Số mẫu và median theo giờ được tính từ các phép đo đã xác minh. Hai tick trùng timestamp và giá vẫn được nhận khi có hai sequence độc lập trong nguồn đã đăng ký. Các kiểm tra coverage và authority đã đóng ở R7–R9 được giữ nguyên.

## Bằng chứng kiểm thử

- `tests/test_r1_data_r9_independent_qa.py` bỏ dấu `xfail(strict=True)` của 7 ca. Giữ nguyên assertion và đối chứng dương đầy đủ trước từng biến thể.
- Bảy biến thể kiểm giá sai, sequence không tồn tại, tái sử dụng sequence, hash chưa đăng ký, nguồn hỏng, identity sai và thiếu nguồn.
- Test R7/R8 và test export dùng nguồn tổng hợp có hash đăng ký bằng `monkeypatch` trong phạm vi test. Đối chứng tick trùng timestamp/giá và kiểm tra median, count, M1 giữ nguyên mục đích. Một lần chạy regression đầu tiên phát hiện fixture dương R8 thiếu nguồn; đã bổ sung nguồn và chạy riêng ca đó đạt.
- Regression toàn bộ `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/` kết thúc với exit 0, **151 passed in 219.58s**, 0 failure và 0 xfail.

## File và toàn vẹn

Sửa `tools/r1_data_validator.py`, `tests/test_r1_data_export.py`, `tests/test_r1_data_r7_independent_qa.py`, `tests/test_r1_data_r8_independent_qa.py`, `tests/test_r1_data_r9_independent_qa.py` và `CHANGELOG.md`. Tạo báo cáo này. SHA-256 trước và sau của mã và test nằm trong changelog.

Baseline, preset, preregistration, research authority và research gates giữ nguyên. Bốn registry thật của session, spread source, quyết định M1 và broker probe vẫn rỗng. Không tạo authority thật.

SHA-256 blob Git của các file đóng băng đã đối chiếu với base và giữ nguyên.

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

## Rủi ro và blocker còn lại

- Kết quả dùng dữ liệu tổng hợp và registry giả lập trong test. Chưa có nguồn spread, session, broker hoặc quyết định M1 thật được DO phê duyệt.
- Chưa nghiệm thu dữ liệu thật hoặc P01. Trạng thái dữ liệu vẫn `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` khi thiếu authority.
- Không full acquisition, không cấp phép M1, không mở DEV/HOLDOUT. QA độc lập cần kiểm tra candidate trước quyết định của DO/Tech Lead.

Dừng tại `READY_FOR_REVIEW`.
