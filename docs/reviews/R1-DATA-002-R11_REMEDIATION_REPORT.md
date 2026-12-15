# R1-DATA-002-R11 — Approved Spread Sample Completeness

**Trạng thái** `READY FOR REVIEW` · R1-DO-023 · P01 / P1

**Ngày** 15/12/2026, Asia/Ho_Chi_Minh

## Bàn giao

| Mục | Giá trị |
|---|---|
| Repository | [quan0604/ai_trading_copilot](https://github.com/quan0604/ai_trading_copilot) |
| Workspace | `r1-prereg-lock` |
| Environment | Windows, Python 3.13.1, pytest, dữ liệu tổng hợp |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Base HEAD | `45e77543ed67f92ea9ab4f9dad1970aec6c4db73` |
| Implementation SHA | `d5ee99e0cc67d46ff1d2e5b4981965b03e2278d0` |
| Remote SHA | Xác minh bằng `git ls-remote` sau push commit bàn giao |

## Xử lý R10-QA-F01

Sau khi kiểm từng measurement với nguồn đã đăng ký, `_verify_spread_measurements` đối chiếu tập `source_sequence` đã dùng với toàn bộ tập sequence của nguồn. Thiếu hoặc thừa sequence đều bị từ chối. Kiểm tra tái sử dụng sequence và khớp timestamp, Bid/Ask giữ nguyên.

Các kiểm tra số mẫu và median theo giờ chỉ tiếp tục khi toàn tập đã đối soát. Thứ tự các dòng không ảnh hưởng kết quả. Cách xử lý dựa trên nguồn mẫu đã được DO phê duyệt theo phạm vi R1-DO-023 và R1-AMB-005. Không bổ sung cơ chế chọn mẫu.

## Bằng chứng kiểm thử

- Trước sửa, chạy riêng ca strict xfail R10 với `--runxfail` cho thấy bảng tập con có lợi được chấp nhận. Ca thất bại tại assertion nhận sai tập.
- Bỏ dấu `xfail(strict=True)` của ca R10, giữ nguyên assertion. Bổ sung đối chứng toàn tập, đảo thứ tự, tập con bất lợi và tái sử dụng sequence. Ca tập con bất lợi cũng tái hiện lỗi trước sửa.
- Test tập con giữ nguồn và hash đã đăng ký giả lập, cập nhật count, median và cost để kiểm đúng nguyên nhân. Các test nguồn, identity, hash và phép đo đã đóng vẫn chạy trong suite.
- Test tập trung `python -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/test_r1_data_r10_independent_qa.py --tb=short` đạt **12 passed in 5.64s**, exit 0.
- Regression toàn bộ `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/` đạt **163 passed in 212.41s**, 0 failure, 0 xfail, exit 0.

## File và toàn vẹn

Sửa `tools/r1_data_validator.py`, `tests/test_r1_data_r10_independent_qa.py` và `CHANGELOG.md`. Tạo báo cáo này. SHA-256 trước và sau của mã và test nằm trong changelog.

Baseline, preset, preregistration, research authority và research gates giữ nguyên. Bốn registry thật của session, spread source, quyết định M1 và broker probe vẫn rỗng. Không tạo authority thật.

SHA-256 blob Git của các file đóng băng đã đối chiếu với base và giữ nguyên.

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/R1_PREREGISTRATION.md` | `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` |

## Rủi ro và blocker

- Bằng chứng dùng dữ liệu tổng hợp và registry giả lập trong test. Nguồn thật và quyết định M1 còn chờ DO phê duyệt.
- Chưa nghiệm thu dữ liệu thật hoặc P01. Thiếu authority vẫn chặn data readiness.
- Không cấp phép M1, không full acquisition và không mở DEV/HOLDOUT. QA độc lập cần kiểm tra candidate trước quyết định của DO/Tech Lead.

Dừng tại `READY_FOR_REVIEW`.
