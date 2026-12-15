# R1-DATA-002-R9 — Focused QA Closure

**Status** `READY FOR REVIEW` · R1-DO-019 · P01 / P0

**Ngày** 15/12/2026, Asia/Ho_Chi_Minh

## Bàn giao

| Mục | Giá trị |
|---|---|
| Workspace | `r1-prereg-lock` |
| Environment | Windows, Python 3.13, pytest, dữ liệu tổng hợp |
| Remote | https://github.com/quan0604/ai_trading_copilot.git |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Base HEAD | `c35e7a3bab99d84804cc4b71540fc0506b3c1d7c` |
| Implementation SHA | 4aebbdc74f404418e9e087ab1ef7464bcfaa7153 |
| Remote SHA | Xác minh bằng git ls-remote sau push commit bàn giao |

## Finding resolution

| Finding | Xử lý | AC |
|---|---|---|
| R8-QA-F01 | Thu và kiểm cửa sổ H1 đến LO+4h cho M5/ticks và M1; cắt kỳ vọng theo giờ đóng đã xác minh. Dùng giờ mở London theo DST. | PASS |
| R8-QA-F02 | Chặn timestamp/Bid/Ask trùng dù đổi quote ID. Chỉ nhận các source_sequence độc lập khi khớp bản ghi nguồn có SHA trong registry DO. | PASS |
| R8-QA-F03 | Exporter và validator gọi cùng hàm đọc Calendar PIT, áp cutoff H1/H2 và kiểm các trường lịch. | PASS |
| R8-QA-F04 | Ngoại lệ ngày nghỉ, đóng sớm và giờ phiên cần evidence có SHA thuộc registry session DO, khớp symbol/server/source. Thiếu phê duyệt không miễn coverage. | PASS |

## Test evidence

- `python -B -m pytest -q -p no:cacheprovider --basetemp <temporary-directory> tests/test_r1_data_r8_independent_qa.py --tb=short` — 35 passed in 19.67s, exit 0.
- Regression toàn bộ `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/` — Exit 0, `135 passed in 230.93s (0:03:50)`, 0 failure / 0 xfail..
- Lượt đầu có 2 lỗi regression về thống kê và thông báo khi thiếu cột known_at_utc. Đã sửa, chạy lại 2 ca đạt và xác nhận trong suite cuối.
- Bốn strict xfail R8 đã trở thành test thường. Có đối chứng và ca âm cho DST/đóng sớm M1, spread trùng với và thiếu source sequence, cutoff PIT và session chưa đăng ký hoặc sai identity.
- Các test session dương chỉ đăng ký SHA giả bằng monkeypatch trong test. Không thêm phê duyệt thật.

## File và toàn vẹn

Sửa `tools/r1_data_validator.py`, `tools/r1_mt5_data_export.py`, ba file test `test_r1_data_export.py`, `test_r1_data_r7_independent_qa.py`, `test_r1_data_r8_independent_qa.py` và `CHANGELOG.md`. Tạo báo cáo này. SHA-256 trước/sau của mã và test nằm trong changelog.

Baseline, preset, preregistration, research authority và research gates giữ nguyên. Registry session, spread source, M1 và broker probe đều rỗng trong source.

## Rủi ro và blocker

- Chưa có evidence broker, session và spread thực được DO phê duyệt. Hash registry chỉ được cập nhật khi có quyết định hợp lệ.
- Dữ liệu thật vẫn `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`. Chưa cấp phép M1 hoặc nghiệm thu P01.
- Không chạy full acquisition, DEV/HOLDOUT hay giao dịch thật. QA độc lập cần tái kiểm toán candidate trước quyết định TL/DO.

Dừng tại `READY_FOR_REVIEW`.
