# EXP-010-R1-QA — Rà soát độc lập HistData Adapter

**Authorization:** R1-DO-038
**Verdict:** `REMEDIATION_REQUIRED`
**Candidate reviewed:** `7aad8b655e35a66404a042ceffc0e89d8fbcfa0e`
**QA commit:** `8968ba0bf26b09ccd9e1c050dde3f1918a29c2d5`
**Branch:** `research/r1-xauusd-quant-to-bot`
**Environment:** Windows · Python 3.13.1 · pytest 8.3.4

## Kết luận

Adapter parse được archive hợp lệ, kiểm định CRC ZIP, stream CSV theo block, giữ nguyên timestamp/sequence nguồn và Decimal, kiểm tra SHA-256 cùng byte count khi tạo manifest, và chỉ công bố download sau khi parse toàn bộ stream. Các phép thử tổng hợp xác nhận mismatch archive tháng, lỗi body download và archive lỗi không để lại file đích hoặc file tạm.

Chưa khuyến nghị chuyển sang acquisition EXP-020 cho tới khi chủ sở hữu xử lý hoặc chấp thuận có ghi nhận các finding High/Medium bên dưới, nhất là CSV chỉ có dòng trắng, resume không khóa phiên bản code hiện hành và redirect không ràng buộc đích cuối. Không sửa implementation trong lượt QA này.

## Findings

| Severity | Finding | Hành vi mong đợi | Hành vi thực tế và tái hiện |
|---|---|---|---|
| High | CSV chỉ có dòng trắng được chấp nhận | Archive không có tick hợp lệ phải bị từ chối | `test_blank_only_csv_is_accepted_as_zero_rows` cho thấy `file_size > 0` vượt qua kiểm tra rỗng; iterator trả về 0 tick. Có thể tạo manifest với `row_count=0`. |
| Medium | Resume không ràng buộc phiên bản adapter đang chạy | Resume phải từ chối manifest dùng parser/schema không tương thích với implementation hiện hành | `test_resume_missing_version_keys_can_pass` dùng giá trị tùy ý giống nhau như `parser_version='v'`, `schema_version='v'`; kiểm tra equality vẫn pass dù khác constants `PARSER_VERSION`/`SCHEMA_VERSION`. |
| Medium | Redirect không kiểm tra URL cuối | Chỉ chấp nhận redirect HTTPS tới host HistData đã cho phép và lưu URL cuối trong provenance | `_histdata_url` chỉ kiểm URL ban đầu. Mô phỏng response cuối ngoài host cho thấy adapter không có kiểm tra URL đích. Không thực hiện redirect HTTP trực tiếp ra mạng; chuỗi redirect thực tế chưa được kiểm chứng. |
| Medium | Không có guard bảo đảm raw được lưu ngoài repository | Luồng acquisition phải từ chối đích nằm trong repository hoặc cung cấp guard tương đương trước khi ghi raw | `test_arbitrary_destination_is_accepted_without_external_storage_policy` chứng minh download ghi file vào thư mục caller chọn mà không có repository-root/external-storage policy. Probe chỉ ghi ZIP tổng hợp trong thư mục tạm. |
| Low | Chỉ phát hiện duplicate liền kề | Duplicate theo định nghĩa contract cần được phát hiện dù có tick cùng timestamp xen giữa, hoặc giới hạn đó phải được ghi rõ | `test_nonadjacent_same_timestamp_different_tick_is_accepted` tạo ba dòng cùng timestamp, hai dòng đầu/cuối giống nhau với một quote khác xen giữa; parser chấp nhận cả ba. Exact duplicate sequence liền kề bị reject. |
| Low | Status member được nạp trọn vào bộ nhớ | Dùng streaming hoặc giới hạn kích thước cho member phụ để duy trì giới hạn bộ nhớ rõ ràng | CSV/ZIP tick được xử lý theo block và trạng thái parser có bộ nhớ hằng số, nhưng `zf.read(status)` nạp toàn bộ TXT vào bộ nhớ. Bounded-memory claim vì vậy không có ceiling cho member status. |

## Phạm vi kiểm tra

- **F01:** kiểm tra timestamp nguồn, ngày/giờ lịch, Decimal, giá hữu hạn và Bid/Ask hợp lệ qua fixture hiện có.
- **F02:** kiểm tra thứ tự tăng dần, duplicate liên tiếp và duplicate không liền kề. Việc giữ `previous`/`previous_tick` chỉ dùng bộ nhớ hằng số.
- **F03 / Windows path safety:** xác nhận suffix `.zip`, resolve parent, không ghi đè đích có sẵn, tạo file tạm cùng thư mục và hard-link sau validation. Probe parent symlink bị skip vì account Windows không có quyền tạo symlink (`WinError 1314`), do đó xử lý junction/reparse point chưa được xác minh. Download tới đường dẫn caller chọn được chấp nhận.
- **F04:** `test_manifest_provenance_and_hash_mismatch` kiểm archive SHA và byte count khớp/không khớp. CSV hash được stream theo block; status hash khớp bytes nhưng member status nạp trọn vào memory.
- **F05:** kiểm thiếu/đổi các trường resume bắt buộc; phát hiện giá trị version không được so với constants implementation.
- **F06:** kiểm GET/POST mock, URL scheme/host đầu vào, body lỗi, cleanup temp và hành vi redirect bằng response mô phỏng. Không gửi request mạng thật.
- **F07:** kiểm tên member, source month, timestamp lệch archive month, status TXT và CSV rỗng byte. CSV whitespace-only lọt qua.
- **Manifest binding:** archive trên đĩa được hash lại và so với `download.archive_sha256` cùng `byte_count`; mismatch bị từ chối. Response final URL không có kiểm chứng.
- **Raw pilot:** không thấy HistData pilot ZIP trong hai workspace đã rà; không tải dữ liệu.
- Không có backtest, acquisition, DEV/HOLDOUT, MT5 runtime hoặc thay đổi adapter/protocol/P01/R1 tooling.

## Bằng chứng kiểm thử

- Môi trường hiện tại: `python --version` → `Python 3.13.1`; `python -m pytest --version` → `pytest 8.3.4`. Không cần cài dependency.
- `python -m pytest -q tests/test_exp010_histdata.py tests/test_exp010_r1_independent_qa.py` → **16 passed, 1 skipped**.
- `python -m pytest -q` → **198 passed, 1 skipped in 335.96s**.
- Skip duy nhất là symlink parent test do quyền Windows (`WinError 1314`). Sau pytest, interpreter báo `PermissionError` trong cleanup callback trên thư mục `pytest-current`; test suite đã trả exit code thành công và không có test failure.
- QA probes chỉ dùng dữ liệu ZIP tổng hợp. Không có dữ liệu raw hoặc token thật trong fixture.

## Files

- `tests/test_exp010_r1_independent_qa.py` — probes tổng hợp cho Windows symlink permission và arbitrary destination policy.
- `docs/reviews/EXP-010-R1_QA_REPORT.md` — kết luận và findings.
- `CHANGELOG.md` — cập nhật kết quả xác minh trên Windows.
