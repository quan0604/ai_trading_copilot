# EXP-010-R2-QA — Bằng chứng kiểm thử

**Candidate** `b46af25631eb4f5a52c6044148454784e95564dc`

Windows, Python 3.13.1, pytest 8.3.4. Không cần cài dependency. Mọi ZIP, HTTP response và authority refs trong probe đều tổng hợp. Không có request HistData thật.

## Focused

```powershell
python -m pytest -q -rsx tests/test_exp010_histdata.py tests/test_exp010_r1_independent_qa.py tests/test_exp010_r2_final_qa.py --basetemp <temporary-directory>
```

**30 passed, 1 skipped, 3 xfailed in 24.76s**, exit code **0**. Test symbolic link bị skip vì tài khoản Windows thiếu quyền tạo link. Test junction Windows thật đã chạy và pass. Probe reparse dùng mock bổ trợ cũng pass.

## Full regression

```powershell
python -m pytest -q -rsx
```

**212 passed, 1 skipped, 3 xfailed in 304.67s**, exit code **0**. Sau khi in kết quả, callback cleanup của pytest báo `PermissionError [WinError 5]` tại `pytest-current` trong thư mục tạm Windows. Callback không làm đổi mã thoát đã quan sát. Ba xfail là các finding có chủ đích trong [QA report](EXP-010-R2_QA_REPORT.md).

## Xác nhận finding

```powershell
python -m pytest -q --runxfail tests/test_exp010_r2_final_qa.py::test_advertised_http_length_mismatch_is_rejected tests/test_exp010_r2_final_qa.py::test_archive_replacement_cannot_diverge_from_metadata tests/test_exp010_r2_final_qa.py::test_manifest_cannot_bind_rows_from_a_temporarily_replaced_archive --basetemp <temporary-directory>
```

**3 failed**, exit code **1** như dự kiến. Hai test đầu lần lượt cho thấy response thiếu byte vẫn được công bố và iterator đọc tick từ file thay thế. Test cuối cho thấy manifest có `row_count=2` khi archive có hash đã xác nhận chứa một dòng. Test dùng `xfail(strict=True)` trong regression thông thường để giữ các lỗi này hiển thị.

## Phạm vi bổ sung

- Probe vòng lặp 30 tháng từ 2023-07 đến 2025-12 dùng một tick tổng hợp/tháng, kiểm hash ZIP, manifest JSON và resume. Đây là kiểm tra giao diện offline, chưa đo throughput hoặc kích thước archive thật.
- Kiểm CRC hỏng, download bị ngắt, tranh chấp khi publish, redirect cho phép và bị chặn, status lớn đọc theo block, containment repo/worktree, Windows path và junction.
- `git diff --check` và SHA-256 baseline/protocol được kiểm trước bàn giao. Hash protocol v1.1 là `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907`.
