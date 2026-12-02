# Báo cáo bàn giao — GD0-DATA-001 (Strategy Parity Analyzer)

- **Task ID:** GD0-DATA-001
- **Status:** READY FOR REVIEW
- **Workspace:** worktree `gd0-data-parity` (repo gốc không thay đổi)
- **Environment:** Python 3.13.1, chỉ thư viện chuẩn. `openpyxl` chưa cài; không cài toàn hệ thống. Nhánh đọc XLSX **chưa được kiểm thử**.
- **Git remote:** `origin` = `https://github.com/quan0604/ai_trading_copilot.git`. Repository PUBLIC (giữ nguyên theo GD0-DEC-001).
- **Branch:** `feature/gd0-data-parity`
- **Base:** `4765926ff2b42bf54473a3d1406a2b969ca8b582`
- **HEAD SHA:** ghi trong báo cáo chat, không ghi trong file này (một commit không chứa SHA của chính nó).

Không có dữ liệu thật trong bản này. Mọi fixture là SYNTHETIC. Kết quả unit test PASS chỉ chứng minh công cụ xử lý đúng các tình huống đã mô tả. **Nó không chứng minh dữ liệu TradingView và MT5 thực tế đã khớp.**

## 1. Kết quả tổng hợp

| Hạng mục | Kết quả |
|---|---|
| `tools/parity.py` (chỉ thư viện chuẩn) | Tạo mới — PASS |
| `tests/test_parity.py`: 18 test (15 tình huống bắt buộc + 3 bổ sung) | 18/18 OK — PASS |
| Fixture SYNTHETIC trong `tests/fixtures/synthetic/` | Tạo mới, có README và generator — PASS |
| Báo cáo mẫu SYNTHETIC (`.md` và `.csv`) trong `reports/summary/` | Tạo mới — PASS |
| Không sửa EA v1.0/v1.1, Pine, baseline, preset | PASS (SHA-256 baseline khớp, xem mục 8) |
| Không sửa `CHANGELOG.md` dùng chung | PASS (changelog nằm trong mục 7 của báo cáo này) |
| Không merge, không force push, không đổi repo sang private | PASS |
| Không tự gán nguyên nhân (FEED, ATR, ...) | PASS — mặc định `UNKNOWN / OPEN`, chỉ gán khi có file `--evidence` |
| Đổi `.gitignore` (2 dòng phủ định, xem mục 8) | Có — cần Tech Lead xem |

## 2. Đối chiếu nguồn (đã kiểm trong baseline, không đoán)

**Pine AUDIT2** — số dòng theo `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`:

| Dòng | Kind | Số trường | Công cụ dùng |
|---|---|---|---|
| 446 | META (17 trường, không có CONFIG_ID) | 17 | Có — `_pine_meta` |
| 459 | `AUDIT2,GAP,...` (log.warning) | — | Đếm |
| 486 | LEG (18 trường; `eid` ở trường 6, `why` ở 7, `exit_price` ở 10) | 18 | Có — chỉ leg TP |
| 509 | `QTY_MISMATCH,...` (log.warning, không có tiền tố AUDIT2) | — | Đếm, không phân tích |
| 529 | FILL (13 trường; entry ở 3, TP1 ở 11, RUN TP ở 12) | 13 | Có |
| 535 | `AUDIT2,NO_FILL,...` (log.warning) | — | Đếm |
| 571 | POSITION (31 trường; sl0 ở 8, sl cuối ở 9, `tp1Hit` ở 27) | 31 | Có |
| 693 | CANDIDATE | — | Không dùng (ngoài phạm vi đối chiếu) |
| 821 | ORDER (19 trường; `pKey` ở 1, `d` ở 3, close 4, planned 5, sl 6, TP1 11, RUN TP 12) | 19 | Có — nguồn tín hiệu |
| 835, 936 | SIZE_REJECT, RESEARCH_SUMMARY | — | Không dùng |
| 937 | SUMMARY | — | Không dùng |

- Quy ước TP trong Pine: `exit_id` = `TP1` hoặc `RUN`, `exit_comment` = `TP1`/`SL` (leg TP1), `TP2`/`SL`/`BE/Trail` (leg RUN) — xem dòng 462–477 và 845–849. Công cụ chỉ coi là TP khi `(TP1, TP1)` hoặc `(RUN, TP2)`.
- `pKey = time_close` (ms UTC) — khóa liên kết.
- META không có CONFIG_ID (đã xác nhận). Ghi UNVERIFIED trong báo cáo. Chờ task 0.1.

**MT5 EA v1.1** — theo `docs/contracts/mt5_audit_v11.md` (commit c0c2d3c trên `feature/gd0-mql5-parity`). Header của 9 KIND được kiểm đúng từng cột. Dùng `signal_close_utc_ms` làm khóa, `spread_pts` tính theo points và nhân với META `point`.

## 3. Thuật toán và định nghĩa

- **Khóa khớp:** CONFIG_ID + `signal_close_utc_ms` + huong (1/-1). Khớp 1-1, không dung sai thời gian.
- **Phân loại:** MATCHED, TV_ONLY, EA_ONLY, WRONG_DIRECTION (cùng khóa, khác hướng; tính một lần cho mỗi bên trong tổng), DUPLICATE_TV, DUPLICATE_EA, INVALID_DATA. Trùng lặp và dữ liệu hỏng đều được liệt kê, không bị bỏ im lặng.
- **Chỉ số:** Jaccard = M/(TV+EA−M); Recall = M/TV; Precision = M/EA. Mẫu số bằng 0 hiển thị **N/A**. Ngưỡng 90% chỉ là ngưỡng kỹ thuật, **không** phải Gate PASS.
- **Cửa sổ mặc định:** từ 2026-11-01T17:00:00Z (bao gồm) đến 2026-11-27T17:00:00Z (loại trừ) = 02/11 00:00 đến 28/11 00:00 giờ Việt Nam. Có thể ghi đè bằng `--from` / `--to`; báo cáo ghi rõ cửa sổ đã dùng.
- **SL/TP:** so SL ban đầu với SL ban đầu, TP dự kiến với TP dự kiến, và giá sau fill tách riêng. SL cuối chỉ so với SL cuối của EA, không so với SL ban đầu. Dung sai = 0,5 × trung vị spread (đơn vị giá). Báo cáo ghi trung vị, lớn nhất, số vượt dung sai, số thiếu dữ liệu. Thiếu META `point`, thiếu `spread_unit`, hoặc `spread_unit` khác `points` đều dẫn đến **UNVERIFIED**.
- **Nguyên nhân:** chỉ gán từ file `--evidence` (cột: signal_close_utc_ms, dir, cause, status, evidence). Trạng thái CONFIRMED bắt buộc có nội dung bằng chứng.

## 4. Tình huống bắt buộc → test

Bảng có 15 dòng vì mục "chênh lệch giá" được tách thành trong và ngoài dung sai.

| # | Tình huống | Test | Kết quả |
|---|---|---|---|
| 1 | Khớp đầy đủ | `test_01_full_match` | PASS |
| 2 | EA thừa tín hiệu | `test_02_ea_extra_is_ea_only` | PASS |
| 3 | EA thiếu tín hiệu | `test_03_ea_missing_is_tv_only` | PASS |
| 4 | Sai hướng | `test_04_wrong_direction_counts_once_in_each_side` | PASS |
| 5 | Trùng lặp (cả hai bên) | `test_05_duplicates_are_reported_not_dropped` | PASS |
| 6 | CONFIG_ID không khớp (META Pine và tên file EA) | `test_06_config_mismatch_in_pine_meta_and_file_name` | PASS |
| 7 | Thời gian UTC ISO và epoch ms; từ chối giây | `test_07_timestamps_utc_iso_and_epoch_ms` | PASS |
| 8 | Biên cửa sổ (từ bao gồm, đến loại trừ) | `test_08_window_from_inclusive_to_exclusive` | PASS |
| 9 | TP1 và RUN không đếm đôi | `test_09_tp1_and_run_legs_not_double_counted` | PASS |
| 10 | Lệch giá trong dung sai | `test_10_price_diff_inside_tolerance` | PASS |
| 11 | Lệch giá ngoài dung sai | `test_11_price_diff_outside_tolerance` | PASS |
| 12 | Spread thiếu hoặc sai đơn vị → UNVERIFIED | `test_12_missing_or_wrong_unit_spread_is_unverified` | PASS |
| 13 | Không có tín hiệu → N/A, không hiện 100% | `test_13_no_signals_gives_na_not_100_percent` | PASS |
| 14 | Log cắt cụt hoặc thiếu META | `test_14_truncated_pine_line_and_missing_meta` | PASS |
| 15 | CSV hỏng hoặc dữ liệu không hợp lệ (báo cáo, không bỏ qua) | `test_15_broken_ea_csv_reported_as_invalid` | PASS |

Bổ sung: `test_16` (nguyên nhân mặc định UNKNOWN; CONFIRMED cần bằng chứng), `test_17` (không trộn nhiều lần chạy EA), `test_18` (CLI end-to-end trên fixture SYNTHETIC, kiểm tra không có đường dẫn đầy đủ trong báo cáo).

## 5. Kết quả kiểm thử

Lệnh: `python -m unittest discover -s tests -v`
Kết quả: **Ran 18 tests — OK** (khoảng 0,9 giây).

Lệnh demo (một dòng, dùng fixture SYNTHETIC):
```
python tools/parity.py --config-id V31-A-20261127 --pine-log tests/fixtures/synthetic/pine_audit_SYNTHETIC.log --ea-dir tests/fixtures/synthetic/ea_csv_SYNTHETIC --tv-trades tests/fixtures/synthetic/tv_list_of_trades_SYNTHETIC.csv --tv-trades-utc-offset 7 --evidence tests/fixtures/synthetic/evidence_SYNTHETIC.csv --out-dir reports/summary --synthetic
```
Kết quả: TV=9, EA=8, MATCHED=5, TV_ONLY=2, EA_ONLY=1, WRONG_DIRECTION=1, DUPLICATE=2, INVALID=1. Jaccard 41,67%. Kết luận: "KHONG KET LUAN" vì có một INVALID_DATA (đúng theo thiết kế).

## 6. Hướng dẫn chạy cho PO (khi có file thật)

Bước 1. Chạy kiểm thử:
```powershell
python -m unittest discover -s tests -v
```

Bước 2. Xuất các file đầu vào thật, đặt trong `data/` (không commit). Ví dụ:
- Pine Logs của run (file text chứa dòng `AUDIT2,...`)
- Thư mục chứa `EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv` từ `Common\Files` của MT5
- (Tuỳ chọn) List of trades của TradingView

Bước 3. Chạy đối chiếu (mui gio 7 cho Viet Nam):
```powershell
python tools\parity.py --config-id V31-A-20261127 --pine-log data\<ten_pine_log>.log --ea-dir data\<thu_muc_ea> --tv-trades data\<list_of_trades>.csv --tv-trades-utc-offset 7 --out-dir reports
```
Báo cáo nằm trong `reports\` (không commit).

Nếu dùng XLSX cho List of trades, cài openpyxl trong môi trường ảo riêng (không cài toàn hệ thống):
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install openpyxl
.venv\Scripts\python tools\parity.py --config-id V31-A-20261127 --pine-log data\<ten>.log --ea-dir data\<thu_muc_ea> --tv-trades data\<ten>.xlsx --tv-trades-utc-offset 7 --out-dir reports
```

## 7. Changelog nội bộ (không sửa `CHANGELOG.md` dùng chung)

| Ngày | Task | File | Thay đổi | Lý do | Hash trước | Hash sau |
|---|---|---|---|---|---|---|
| 2026-11-30 | GD0-DATA-001 | `tools/parity.py` | Tạo mới | Công cụ đối chiếu | — | xem commit |
| 2026-11-30 | GD0-DATA-001 | `tests/test_parity.py` | Tạo mới | 18 test | — | xem commit |
| 2026-11-30 | GD0-DATA-001 | `tests/fixtures/synthetic/*` | Tạo mới (SYNTHETIC) | Fixture và generator | — | xem commit |
| 2026-11-30 | GD0-DATA-001 | `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.{md,csv}` | Tạo mới (SYNTHETIC) | Báo cáo mẫu | — | xem commit |
| 2026-11-30 | GD0-DATA-001 | `.gitignore` | Thêm 2 dòng phủ định (xem mục 8) | Cho phép commit fixture `.log` và báo cáo tổng hợp `.csv` | xem commit | xem commit |
| 2026-11-30 | GD0-DATA-001 | `docs/reviews/GD0-DATA-001_handover.md` | Tạo mới | Báo cáo bàn giao | — | xem commit |

## 8. Git, bảo mật và SHA baseline

**SHA-256 baseline (kiểm trên worktree trước khi commit) — khớp, không đổi:**

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |

**Đổi `.gitignore`:** hai dòng phủ định được thêm, sau các luật tương ứng để ghi đè:
- `!reports/summary/**/*.csv` (sau `*.csv`): cho phép báo cáo tổng hợp SYNTHETIC. `reports/` vẫn bị loại trừ.
- `!tests/fixtures/**/*.log` (sau `*.log`): cho phép file log mẫu trong fixture. Dữ liệu thô vẫn bị loại trừ.
Đã kiểm `git check-ignore -v` và `git add --dry-run -A`: mọi file dự định commit đều được thêm, không có file nào bị loại ngoài ý muốn.

**Quyền riêng tư:** đã quét nội dung các file mới (tên người dùng, email, `Users\`, đường dẫn tuyệt đối). Không có kết quả thật. Báo cáo dùng tên file ngắn (không dùng đường dẫn đầy đủ). Có một test kiểm tra điều này (`test_18`).

## 9. Rủi ro, giới hạn và việc còn lại

1. **Pine META không có CONFIG_ID** (baseline v3.1). CONFIG_ID lấy từ `--config-id`, ghi UNVERIFIED. Chờ task 0.1 (Pine v3.1.1).
2. **Định dạng List of trades là giả định:** cột `Type` và `Date and time`, mui gio do người chạy khai báo. Chưa đối chiếu với file xuất thật. Đây chỉ là đối chiếu phụ, không dùng để kết luận.
3. **XLSX chưa kiểm thử** (openpyxl chưa cài). Có hướng dẫn cài trong môi trường ảo.
4. **Hợp đồng EA mục 7 — chưa kiểm hai bất biến:** (3) không có dấu phẩy trong giá trị và (6) `spread_pts` là số nguyên không âm. Công cụ đọc `spread_pts` như số thập phân và không kiểm dấu phẩy trong giá trị. Ghi vào backlog. Ngoài ra, file CSV fixture được lưu với kết thúc dòng LF do `.gitattributes` (`text=auto eol=lf`); bộ đọc chấp nhận cả CRLF lẫn LF, nên không ảnh hưởng kết quả.
5. **Cảnh báo `QTY_MISMATCH` và `RECOVERY`** của Pine không bắt đầu bằng `AUDIT2,`. Công cụ chỉ đếm, không phân tích.
6. **TP2 dự kiến:** Pine ghi `NA` khi dùng trailing (không có TP cố định), trong khi EA ghi `trail`. Khi đó cặp so sánh bị tính là thiếu dữ liệu. Công cụ không suy luận thay.
7. **Mốc DST mùa thu của EA** (giờ mơ hồ) vẫn UNVERIFIED theo hợp đồng. Công cụ dùng `signal_close_utc_ms` trực tiếp nên không phụ thuộc vào vấn đề này.
8. **Dữ liệu thật chưa có:** không có kết quả đối chiếu thật. Tỷ lệ khớp thật chỉ có sau khi PO chạy trên file thật.
9. **Nguyên nhân chưa xác định:** mọi mismatch trong báo cáo SYNTHETIC đều là `UNKNOWN/OPEN`, trừ một dòng HYPOTHESIS có nhãn SYNTHETIC.

## 10. Đề xuất bước tiếp theo

1. Tech Lead nghiệm thu GD0-DATA-001. Lưu ý đặc biệt: thay đổi `.gitignore` (mục 8).
2. PO xuất Pine Logs, file EA CSV và List of trades của một run thật, theo mục 6. Đối chiếu sẽ là bước đầu tiên có dữ liệu thật.
3. Task 0.1 (Pine v3.1.1): thêm CONFIG_ID vào META để bỏ trạng thái UNVERIFIED.
