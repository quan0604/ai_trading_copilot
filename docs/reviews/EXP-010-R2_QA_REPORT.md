# EXP-010-R2-QA — Xác minh độc lập HistData Adapter

| Thuộc tính | Giá trị |
|---|---|
| Ủy quyền | R1-DO-040 |
| Candidate | `b46af25631eb4f5a52c6044148454784e95564dc` |
| Nhánh | `research/r1-xauusd-quant-to-bot` |
| Workspace | `r1-prereg-lock` · Windows · Python 3.13.1 · pytest 8.3.4 |
| Verdict | `REMEDIATION_REQUIRED` |

## Kết luận

Sáu finding R1 đã được xử lý trong các đường kiểm thử thông thường. Hai khoảng trống mới về tính toàn vẹn vẫn tái hiện được bằng dữ liệu tổng hợp. Một manifest có thể ghi số dòng của archive khác với SHA-256 đã xác nhận nếu file bị thay rồi khôi phục giữa các lượt đọc. Một HTTP response kết thúc sớm so với `Content-Length` vẫn được công bố nếu phần nhận được là ZIP hợp lệ. Cần khắc phục và QA lại trước khi xem xét EXP-020.

Đã chạy vòng lặp offline cho đủ 30 tháng nguồn 2023-07 đến 2025-12 với một tick tổng hợp mỗi tháng, qua download mock, tạo manifest, ghi manifest và resume. Kết quả xác nhận giao diện theo tháng trong điều kiện thử nghiệm. Chưa xác minh dung lượng, tốc độ, nguồn cung hoặc hành vi HTTP thực tế của HistData.

## Ma trận nghiệm thu sáu finding R1

| Finding R1 | Kết quả | Bằng chứng |
|---|---|---|
| CSV chỉ có dòng trắng | PASS | Iterator từ chối sau khi đọc hết, download không công bố file. |
| Resume thiếu ràng buộc phiên bản | PASS có giới hạn | Kiểm parser/schema hiện hành, trường bất biến, hash/member/size và authority refs; JSON roundtrip và từng trường bị thay đều được kiểm. Rủi ro thay file giữa các lượt đọc ghi ở finding QA-01. |
| Redirect không kiểm tra đích | PASS | Mô phỏng chuỗi qua `urllib`, chặn HTTP, host ngoài allowlist và đích cuối không xác thực; chuỗi hợp lệ được lưu không có query. |
| Thiếu guard lưu ngoài repo | PASS trong phạm vi kiểm tra | Guard chặn repo/worktree, traversal, tên Windows, root không tồn tại; junction Windows thật và mock thuộc tính reparse đều được kiểm. Cả ZIP và JSON được thử. Symbolic-link test bị skip do quyền Windows. |
| Duplicate không liền kề | PASS | Tick tương đương Decimal trong cùng timestamp bị từ chối dù có tick xen giữa; giới hạn nhóm và thứ tự được kiểm. |
| Status TXT nạp toàn bộ | PASS | Hash status theo block; probe status hơn 3 MiB kiểm các lượt đọc ZIP không vượt kích thước block. |

## Findings mới

| ID / severity | Expected | Actual và tái hiện | Phân loại |
|---|---|---|---|
| QA-01 · Medium | Metadata, các tick và hash trong manifest phải thuộc cùng một archive đã xác minh, hoặc dừng khi file đổi. | `test_archive_replacement_cannot_diverge_from_metadata` thay file sau `parse_archive` và nhận tick mới với hash CSV cũ. `test_manifest_cannot_bind_rows_from_a_temporarily_replaced_archive` mô phỏng thay rồi khôi phục file giữa các lượt đọc. Manifest ghi `row_count=2` trong khi SHA-256 thuộc archive có 1 dòng. | **Blocking**. Cần quyền ghi file trong storage để gây ra; việc sai provenance xảy ra âm thầm trong probe. |
| QA-02 · Medium | Nếu có `Content-Length`, số byte nhận phải khớp trước khi công bố ZIP. | `test_advertised_http_length_mismatch_is_rejected` dùng `http.client.HTTPResponse` trên byte stream tổng hợp. Response khai báo thêm 100 byte, kết thúc sau một ZIP hợp lệ và adapter vẫn công bố file. | **Blocking**. CRC ZIP không chứng minh HTTP body đã nhận đủ theo header. |

Ba regression probe trên được đánh dấu `xfail(strict=True)` để kết quả lỗi hiện rõ và để một bản sửa khiến chúng chuyển sang XPASS cho tới khi cập nhật test. Chạy riêng với `--runxfail` cho **3 failed, exit 1** đúng các hành vi trên. Không thay đổi implementation trong lượt QA.

## Giới hạn vận hành

- Redirect thật, quyền truy cập miễn phí, định dạng archive thực và thời gian tải 30 tháng cần xác minh trong EXP-020 khi được cấp quyền. Mọi HTTP trong QA đều mô phỏng.
- Hard-link và kiểm tra Git worktree đã hoạt động trên thư mục tạm Windows dùng trong test. Filesystem đích cần hỗ trợ hard-link và quyền phù hợp. Guard reparse kiểm tra nhiều lần nhưng không loại trừ hoàn toàn race khi một tiến trình khác có quyền sửa đường dẫn.
- Test symbolic link bị skip do tài khoản không có quyền tạo link. Junction thật đã chạy. Tải thực tế, throughput và mức dùng bộ nhớ trên dữ liệu thật chưa được đo.
- Không tải raw, chạy backtest, MT5 hoặc mở EXP-020. Protocol v1.1, baseline và P01/R1 tooling giữ nguyên.

## Bằng chứng và bàn giao

Xem [test evidence](EXP-010-R2_QA_TEST_EVIDENCE.md) và [probe độc lập](../../tests/test_exp010_r2_final_qa.py). Đề nghị xử lý QA-01 và QA-02, sau đó giao QA độc lập kiểm lại tại SHA mới. Chưa mở EXP-020.

SHA-256 đã đối chiếu theo Git blob và `baseline/SHA256SUMS.txt` cho ba file đóng băng.

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/exploratory/RESEARCH_PROTOCOL.md` | `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907` |
| `src/exploratory/histdata/adapter.py` | `9292dc4d3f893507b860c8a55e95cdbf8306b3e1f2c2f999381c1bc1ac6d5a81` |

Hai hash cuối dùng nội dung Git blob với LF để tránh khác biệt xuống dòng trên Windows.
