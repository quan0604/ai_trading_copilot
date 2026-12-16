# EXP-010-R3-QA — Xác minh độc lập Archive và HTTP

| Thuộc tính | Giá trị |
|---|---|
| Ủy quyền | R1-DO-042 |
| Candidate | `cfbb9243ffa93c3aa19a8a1f053314702c437185` |
| Nhánh | `research/r1-xauusd-quant-to-bot` |
| Môi trường | Windows · Python 3.13.1 · pytest 8.3.4 |
| Verdict | `PASS_WITH_NON_BLOCKING_FINDINGS` |

## Kết luận

Hai finding QA-01 và QA-02 của R2 đã được khắc phục trong các trường hợp đã kiểm tra. Snapshot giữ cùng byte archive cho hash và tick dù đường dẫn nguồn bị thay sau khi đọc. Manifest và bước staging được kiểm hash/kích thước. HTTP có Content-Length được đối chiếu độ dài, HTTP chunked hợp lệ được giải mã, còn response bị cắt hoặc sai header bị từ chối. Cleanup và không ghi đè được kiểm bằng lỗi tổng hợp.

Một race cuối vẫn có thể xảy ra nếu tiến trình khác có quyền ghi vào thư mục external storage và thay file staging ngay tại thao tác hard-link. Đã tái hiện trong test riêng. Đây là giới hạn vận hành được R3 remediation report nêu trước, và chỉ có thể coi là không chặn khi thư mục lưu trữ do người vận hành kiểm soát và không cho tiến trình khác ghi đồng thời. Vì điều kiện này cần xác minh theo nơi lưu raw ở EXP-020, verdict ghi nhận finding không chặn kèm giới hạn đó.

## Xác minh QA-01 và QA-02

| Hạng mục | Kết quả | Probe độc lập |
|---|---|---|
| Snapshot nhất quán khi thay archive nguồn sau khi metadata được tạo | PASS | `test_snapshot_hash_and_ticks_survive_in_place_rewrite` giữ hash, kích thước và tick thuộc snapshot ban đầu. |
| Ba probe gốc về thay archive, manifest và HTTP length | PASS | Ba test R2 chạy ở dạng test thường, không còn `xfail`; manifest và rows khớp archive snapshot. |
| Binding hash và byte count ở snapshot, download và manifest | PASS | `test_manifest_replay_binds_each_immutable_field` đổi lần lượt trường bất biến; `test_changed_download_is_not_published_after_snapshot_validation` thay đường dẫn tải trước staging. |
| Staging hash trước publication | PASS khi không có writer cạnh tranh | Kiểm hash/kích thước staging trước hard-link. Test race riêng bên dưới nêu giới hạn sau lần kiểm tra cuối. |
| Snapshot lifecycle | PASS | `test_snapshot_closes_when_iteration_stops_early_or_fails` xác nhận đóng khi generator được đóng sớm và khi parse row lỗi. |
| Content-Length | PASS | Đúng độ dài được công bố; header sai dạng, trùng, mâu thuẫn `Transfer-Encoding`, thiếu hoặc thừa byte đều bị từ chối. |
| HTTP truncation và chunked | PASS | HTTPResponse tổng hợp xác nhận response có độ dài khai báo bị cắt và chunked thiếu terminator bị từ chối, không công bố file. Chunked hợp lệ được giải mã và xác minh trước khi công bố. |
| CRC ZIP và lỗi tải | PASS | CRC hỏng, body bị ngắt và lỗi parse không tạo file đích, file staging hoặc file tạm còn sót. |
| Atomic publication | PASS trong phạm vi đã thử | Hard-link không ghi đè; tranh chấp khi đích xuất hiện giữ nguyên file cũ và dọn temporary files. |

## Finding không chặn

| ID | Severity | Expected | Actual / reproduction | Điều kiện vận hành |
|---|---|---|---|---|
| QA-03 | Medium, non-blocking có điều kiện | Bytes được hard-link phải còn trùng hash staging đã kiểm | `test_mutated_staging_file_is_not_published_after_hash_check` thay staging ngay trong lời gọi `os.link`. Test với `--runxfail` thất bại vì file đích chứa ZIP thay thế, trong khi record trả về vẫn mang hash ZIP gốc. | Yêu cầu một tiến trình có quyền ghi cùng thư mục staging. EXP-020 phải dùng external root được kiểm soát, tránh writer đồng thời và xác nhận filesystem hỗ trợ hard-link. Nếu không bảo đảm được điều đó, finding trở thành blocker. |

## Sáu finding QA R1

Đã chạy lại cùng focused suite trên candidate R3.

| Finding R1 | Kết quả |
|---|---|
| CSV chỉ có dòng trắng | PASS |
| Resume ràng buộc parser/schema và manifest | PASS |
| Redirect kiểm host và provenance cuối | PASS qua HTTP mock offline |
| Lưu trữ ngoài repo và containment | PASS trong phạm vi guard, junction và reparse đã thử |
| Duplicate không liền kề | PASS |
| Status TXT streaming | PASS, probe kích thước lớn giới hạn lượt đọc theo block |

## Giới hạn có thể kiểm chứng tại EXP-020

- Không request HistData thật. Cần xác nhận redirect, quyền tải miễn phí, content type, header HTTP và nội dung archive thực tế trong acquisition được cấp quyền.
- Vòng lặp offline 30 tháng của QA R2 vẫn là fixture một tick/tháng. QA R3 không đo throughput, dung lượng cần cho snapshot/staging hoặc memory trên dữ liệu thật.
- Filesystem phải hỗ trợ hard-link và external storage cần quyền truy cập được kiểm soát. Windows không cấp quyền symbolic link cho tài khoản này, vì vậy test symlink bị skip. Junction Windows thật và mock reparse đã chạy.
- Các test chunked và HTTPResponse dùng byte stream trong bộ nhớ, không tạo kết nối mạng.

## Phạm vi

Không sửa adapter, protocol v1.1, baseline hoặc P01/R1 tooling. Không tải raw, backtest, dùng MT5 hoặc mở EXP-020. Xem [bằng chứng kiểm thử](EXP-010-R3_QA_TEST_EVIDENCE.md) và [test độc lập](../../tests/test_exp010_r2_final_qa.py).

Đã đối chiếu Git blob cho baseline, preset, protocol và adapter. Các giá trị khớp với baseline/checkpoint R3.

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |
| `docs/research/exploratory/RESEARCH_PROTOCOL.md` | `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907` |
| `src/exploratory/histdata/adapter.py` | `3b62c1035a2c7ba03a453f0b1c1065d98dffb274b74d30012817dd4fa8752858` |
