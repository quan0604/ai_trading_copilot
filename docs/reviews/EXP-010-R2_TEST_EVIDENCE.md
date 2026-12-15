# EXP-010-R2 — Bằng chứng kiểm thử

- **Ủy quyền** R1-DO-039
- **Môi trường** Windows, Python 3.13.1, pytest 8.3.4
**Dữ liệu** ZIP, CSV, HTTP và provenance tổng hợp. Không có request HistData thật.

## Focused

Lệnh cuối cùng

    python -m pytest -q -rs tests/test_exp010_histdata.py tests/test_exp010_r1_independent_qa.py

Kết quả quan sát

    SKIPPED [1] tests\test_exp010_r1_independent_qa.py:116: Windows account lacks symbolic-link privilege
    19 passed, 1 skipped in 2.91s

Exit code 0. Kiểm tra junction Windows đã chạy và PASS. Test symbolic link bị skip vì tài khoản không có quyền tạo symbolic link. Test kiểm tra tên Windows, repository containment, duplicate không liền kề, giới hạn nhóm timestamp, archive trắng, tháng nguồn, redirect trước follow, URL cuối, status streaming, HTTP content type, manifest và phiên bản resume đều nằm trong focused suite.

Lần focused đầu phát hiện lỗi so sánh tuple với list sau JSON roundtrip. Đã chuẩn hóa các trường chuỗi tham chiếu và redirect trước khi so sánh, sau đó chạy lại thành công.

## Full regression

Lệnh

    python -m pytest -q

Kết quả cuối cùng

    201 passed, 1 skipped in 288.44s (0:04:48)

Exit code 0. Sau kết quả, callback cleanup của pytest phát PermissionError WinError 5 khi kiểm tra pytest-current trong thư mục tạm Windows. Lỗi cleanup xuất hiện sau khi suite trả kết quả. Không có test failure trong lần chạy cuối. Các lần chạy toàn bộ trước đó đã dừng khi mã được cập nhật trong quá trình rà soát.

## Kiểm tra phạm vi

- git diff --check và git diff --cached --check không báo lỗi khoảng trắng.
- SHA-256 của ba file baseline/preset khớp baseline/SHA256SUMS.txt.
- Không thay đổi protocol khóa, P01/R1 tooling hoặc baseline.
- Không tải archive thật, chuẩn hóa timezone, chạy backtest hoặc MT5 runtime.
- Kiểm thử HTTP dùng mock. Redirect thực tế của HistData vẫn cần xác minh trong công việc acquisition được cấp quyền riêng.
