# EXP-010-R3-QA — Bằng chứng kiểm thử

**Candidate** `cfbb9243ffa93c3aa19a8a1f053314702c437185`
**Môi trường** Windows · Python 3.13.1 · pytest 8.3.4

Tất cả archive, HTTP response, redirect và nội dung ZIP là synthetic. Không gửi request HistData.

## Focused regression

Lệnh được chạy trên ba bộ test EXP-010.

```powershell
python -m pytest -q -rsx tests/test_exp010_histdata.py tests/test_exp010_r1_independent_qa.py tests/test_exp010_r2_final_qa.py --basetemp <temporary-directory>
```

Kết quả là **50 passed, 1 skipped, 1 xfailed**, exit code **0**. Xfail strict duy nhất ghi nhận race staging khi một tiến trình có quyền ghi file ngay tại hard-link cuối. Skip duy nhất là symlink do tài khoản Windows thiếu privilege. Junction Windows và mock reparse đã chạy.

## Reproduction của race staging

```powershell
python -m pytest -q --runxfail tests/test_exp010_r2_final_qa.py::test_mutated_staging_file_is_not_published_after_hash_check --basetemp <temporary-directory>
```

**1 failed**, exit code **1** như dự kiến. Test thay staging file ngay trước lệnh hard-link. File đích thành ZIP thay thế nhưng record giữ SHA của nội dung gốc.

## Full regression

```powershell
python -m pytest -q -rsx
```

**232 passed, 1 skipped, 1 xfailed in 283.92s**, exit code **0**. Skip là symbolic-link test vì tài khoản Windows thiếu privilege. Xfail strict ghi nhận race staging có điều kiện như mô tả trong QA report. Sau khi in summary, pytest cleanup callback báo `PermissionError [WinError 5]` khi kiểm tra `pytest-current` trong thư mục temp. Callback không đổi exit code.

## Kiểm tra bổ sung

- Ba probe R2 cho archive replacement, manifest binding và HTTP Content-Length hiện là test thường. Chúng được chạy lại trong focused suite và full regression.
- Thử HTTP Content-Length hợp lệ, thiếu byte, vượt byte, sai cú pháp, header lặp và xung đột với `Transfer-Encoding`.
- Thử HTTP chunked hợp lệ và chunked thiếu terminator bằng `http.client.HTTPResponse` trên socket mô phỏng.
- Thử CRC ZIP, interrupted body, cleanup staging, no-overwrite race, snapshot đóng sớm/sau parser error, status đọc block, reparse attribute, Windows junction và vòng lặp offline 30 tháng.
