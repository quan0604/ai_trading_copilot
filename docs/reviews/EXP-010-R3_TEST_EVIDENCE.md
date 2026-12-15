# EXP-010-R3 — Bằng chứng kiểm thử

- Ủy quyền: R1-DO-041
- Môi trường: Windows, Python 3.13.1, pytest 8.3.4
- Dữ liệu: ZIP, CSV và HTTP tổng hợp. Không gửi request HistData thật.

## Focused regression

    python -m pytest -q -rs tests/test_exp010_histdata.py tests/test_exp010_r1_independent_qa.py tests/test_exp010_r2_final_qa.py

    46 passed, 1 skipped in 37.27s

Exit code 0. Ba test strict xfail của QA R2 đã bỏ marker và chạy PASS với điều kiện kiểm tra ban đầu. Probe dùng HTTPResponse tổng hợp xác nhận response khai báo dài hơn số byte nhận bị từ chối. Hai probe còn lại xác nhận thay archive sau khi lấy metadata và thay rồi khôi phục archive không làm sai tick hoặc số dòng manifest.

Bổ sung test Content-Length sai định dạng, trùng header, mâu thuẫn Transfer-Encoding, vượt độ dài, đúng độ dài và không có header. Test ghi đè tại chỗ xác nhận hash và tick cùng thuộc snapshot. Test thay file tải sau khi tạo snapshot xác nhận không công bố file thay thế và dọn file tạm.

## Full regression

    python -m pytest -q -rs

    228 passed, 1 skipped in 297.96s (0:04:57)

Exit code 0. Không có xfail hoặc test failure. Test symbolic link bị skip vì tài khoản Windows thiếu quyền tạo link. Test junction Windows và reparse chạy PASS.

Cả focused và full có thông báo PermissionError [WinError 5] trong callback cleanup của pytest tại pytest-current sau khi in kết quả. Mã thoát quan sát được vẫn là 0.

## Kiểm tra phạm vi

- git diff --check và git diff --cached --check được chạy trước commit.
- Hash baseline/preset và protocol v1.1 được đối chiếu với giá trị trong báo cáo QA R2.
- Không thay đổi protocol, P01/R1 tooling hoặc baseline.
- Không acquisition, backtest hoặc MT5 runtime. Chưa xác minh HTTP HistData thật hoặc throughput trên archive thật.
