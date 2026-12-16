# [R1-DO-045 / EXP-BATCH-01] 2026-12-16 — End-to-End Exploratory Research Engine

Triển khai end-to-end software foundation cho nhánh HistData Exploratory Research (`EXP-020`, `030`, `050`, `060`, `065`, `070`, `080` tooling) tại worktree `r1-prereg-lock` trên `research/r1-xauusd-quant-to-bot`: hợp đồng `Decimal` & hash chuẩn hóa, cấu hình khóa 18+18 ô & ma trận `T0`–`T4`, acquisition preflight/lock/retry, chuẩn hóa hai scenario (`TZ-PROVIDER-EST`, `TZ-NEW-YORK`) kèm DST fold/nonexistent và spread tháng `m-1`, market engine (`EventClock`, Bid-only OHLC, Wilder ATR, warm-up `100 D1 / 200 M15`, look-ahead guard), chiến lược H1/H2 & simulator price-distance `NO_TICK_GRID_APPROXIMATION`, `CAL-RETRO` (`RETROSPECTIVE_NON_PIT`), metrics & cost stress, runner fail-closed (`EXECUTION_BLOCKED_PRE_QA`), reviewer độc lập (`pro`) + TDD fix pass (`7f24a2f`), regression toàn repo (`266 passed, 1 skipped, 1 xfailed`), và pilot live `2024-08` ghi nhận `BLOCKED_EVIDENCE` (`unexpected HTTP content type`) ngoài repo tại `C:\histdata_xauusd_external`. Không sửa `adapter.py` v1.2.1, baseline, preset, protocol v1.1 hay preregistration.

| File | SHA-256 trước | SHA-256 sau (LF) |
|---|---|---|
| `src/exploratory/histdata/contracts.py` | Mới | `614e2099d111f06d487c7ddb52f607bb8c31e17fe5275c23cda3d7f5d1f9da88` |
| `src/exploratory/histdata/acquisition.py` | Mới | `eedbd148bed66b019c8a7ea08af64a86f9c6f97de5f60b8437198f4264fbef0c` |
| `src/exploratory/histdata/normalization.py` | Mới | `8dd405ed2a0d81504239c60627db0802769fbc4f73555a39485a49c2dfd30fa4` |
| `src/exploratory/histdata/market.py` | Mới | `c5c63c5efdc215c2508fe84c7704a89af26a1787be9b9aa18d3710c9baa72987` |
| `src/exploratory/histdata/strategies.py` | Mới | `fab29e98b011dec57a09669b37a97f2a586566ed2e9a8af764d0d860a79994ad` |
| `src/exploratory/histdata/execution.py` | Mới | `0c8ef18cded7f45cfb82aecdee5a81cb5a6d3351661b160bee23127f010a4205` |
| `src/exploratory/histdata/calendars.py` | Mới | `ed1a0f5ecdea9714ba121754b9f807a5c6594bb08205a5fbb78db6c03091b481` |
| `src/exploratory/histdata/metrics.py` | Mới | `ea18a3d03f6648b76960d74b693e721e81d1bb55dddacfe9a60d533fbbf5848d` |
| `src/exploratory/histdata/runner.py` | Mới | `f5de2166c44273f4cf8ed521e0c2d8994de36eda70184dd612a4dd72aa1947f9` |
| `configs/exploratory/scenarios.json` | Mới | `aba95436b81062eec4ccc36e80ccded8e83f253862f033565608a8d1b823c32f` |
| `configs/exploratory/h1_grid.json` | Mới | `6892bae7acfa4ca8d892cfa1d974fabc71b29fdf513a16cdfd8585a84701b94d` |
| `configs/exploratory/h2_grid.json` | Mới | `25498088e31d1700df0d1be98714050810fc6e88fc3bb5793775579a3939360a` |
| `configs/exploratory/tier_cost_matrix.json` | Mới | `e44a793d550e6cc72da3689df5ad93bb2e46a4ffc5ddf814ecc89d8ff31a3dcd` |
| `tools/histdata_xauusd_acquire.py` | Mới | `32d52790bd41492b0eec963eca520982aa07919da7db8a65163880d106037f76` |
| `tools/histdata_xauusd_normalize.py` | Mới | `a686392434f11b7959f2b780c7c47aeab248eba80f9384da3e12983b4b0c19b5` |
| `tools/histdata_xauusd_run.py` | Mới | `8e82c5b77d06a5fbf3e1a8d8fe6312407f975e7d322d03a8092a02971f3f8fe2` |
| `tools/histdata_xauusd_report.py` | Mới | `ac18604819cbc92a2f2dcb62a924773f29aa0cab62d22a65146add52535710ea` |
| `tests/exploratory/*.py` (8 files) | Mới | Xem `docs/reviews/EXP-BATCH-01_IMPLEMENTATION_REPORT.md` |
| `docs/superpowers/plans/2026-12-16-exp-batch-01.md` | Mới | `6bc54de7db9c946d7e3b951c41b180cee58fdb2a8ae5305121544588c843e723` |
| `docs/research/R1_PROGRAM_STATUS.md` | Mới / Cập nhật (`d33ac42d...`) | Xem commit |
| `docs/reviews/EXP-BATCH-01_IMPLEMENTATION_REPORT.md` | Mới | Xem commit |
| `CHANGELOG.md` | `9dcbe36e96a032325cab890cd4bfd8f5a20c5f5fa8290ca9ccceb5d957262f62` | Xem commit |

# [R1-EXP-001-R1] 2026-12-15 — Finalize HistData exploratory protocol

Theo R1-DO-034, chốt acquisition window nguồn 2023-07..2025-12, warm-up tối thiểu 100 D1/200 M15 complete và prior `prevClose`; rút timezone còn hai crosswalk riêng, quy tắc DST/fold xác định; Bid-only OHLC, Decimal execution, planned R/gap handling và khác biệt broker-specific; lagged previous-source-month spread cost với Bid cố định; ma trận T0–T4 phân tầng tránh Cartesian explosion. Đồng bộ dependency map và acceptance. Chỉ cập nhật tài liệu exploratory; không acquire data, code/backtest, thay R1 hoặc xem strategy outcomes.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/research/exploratory/RESEARCH_PROTOCOL.md` | `8326659d09cbc1696303be34800612b681a4e7779cb548530c1c12e556f494cc` | `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907` |
| `docs/research/exploratory/IMPLEMENTATION_PLAN.md` | `e390cdbc3019399a46c5c50448049bf3bd22abd8289310f3064282d77a5f803b` | `2356c4f50fa385b01e6df913d3c61cd8e8a64e23f3a9116f05ee0b4419b87e7b` |
| `CHANGELOG.md` | `874f0cb06d162e0263fee0108cf9c290a5f09267c459557217b2d7dd42fbe44e` | Xem commit |

# [R1-EXP-001] 2026-12-15 — HistData exploratory research protocol

Theo R1-DO-033, thiết kế chương trình exploratory riêng cho HistData XAUUSD ticks, tái sử dụng H1/H2 theo preregistration hiện hữu và xác định timezone/gap/cost/calendar sensitivities, dataset windows, metrics, acceptance, independent QA, roadmap cùng dependency map. Calendar hồi cứu được tách riêng và không tuyên bố PIT; giá/chi phí tính bằng quote-distance. Chỉ thay đổi tài liệu; không tải full dataset, chạy backtest, mở DEV/HOLDOUT, sửa preregistration/production tooling hoặc commit raw. Dừng tại `READY_FOR_REVIEW`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/research/exploratory/RESEARCH_PROTOCOL.md` | Mới | `8326659d09cbc1696303be34800612b681a4e7779cb548530c1c12e556f494cc` |
| `docs/research/exploratory/IMPLEMENTATION_PLAN.md` | Mới | `e390cdbc3019399a46c5c50448049bf3bd22abd8289310f3064282d77a5f803b` |
| `CHANGELOG.md` | `e1f378b7b2be373141fd495114377df49a3945ebdb508ff06d494906b40e9fcb` | Xem commit |

# [R1-FREE-DATA-003] 2026-12-15 — HistData Source Qualification

Theo R1-DO-032, tải lại raw ZIP pilot (hash khớp R1-FREE-DATA-002) và sáu archive tháng 3/10/11 của 2024–2025 qua free browser flow. Đối chiếu DST theo NIST, giá theo CME Gold futures và ghi rõ giới hạn khác spot. Quyền tải/nghiên cứu cá nhân phù hợp với mục đích HistData nêu; timezone raw vẫn `UNKNOWN` do gap chuyển giờ không khớp một crosswalk xác nhận, đơn vị giá chỉ provisional. Kết luận `NO-GO` cho dataset UTC-ready; bàn giao contract/adapter riêng và giới hạn tái sử dụng P01. Raw ZIP ở ngoài repo. Không sửa code/validator/exporter/preregistration; không chạy tests, backtest, DEV hoặc HOLDOUT.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-FREE-DATA-003_QUALIFICATION_REPORT.md` | Mới | `4c5f73032288acfaca0858ede6bbb4d763c81eb357592ddb7722940bcbd44cbf` |
| `CHANGELOG.md` | `426401349f1e94162521d7a55fd1ecac3945a9b7ee3a17f7ec6ff2c34b5fc5fe` | Xem commit |

# [R1-FREE-DATA-002] 2026-12-15 — Pilot tải dữ liệu miễn phí

Kiểm tra Cloud egress sau cập nhật: Dukascopy direct feed trả HTTP 503 từ proxy; HistData Generic ASCII Tick tải được miễn phí cho 2024-08 và 2025-09. Ghi nhận raw ZIP SHA-256, chất lượng mẫu, giới hạn UTC/price scale, GO/NO-GO và đề xuất adapter/contract riêng. Raw ZIP ở ngoài repository; không dùng S3 Requester Pays, không sửa preregistration, không chạy backtest/DEV/HOLDOUT.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-FREE-DATA-002_PILOT_REPORT.md` | Mới | `af05754b797fdbba89eab9d077e47192dbb9f8e2be1326fe8bd113b536982d08` |
| `CHANGELOG.md` | `8d6e2c6c3be3570dda2ae5948e78bcc95f02da58ca5ce4d4df4fce0db725c5a4` | Xem commit |

# [R1-DATA-RECOVERY-001] 2026-12-15 — P02 data recovery decision package

Tổng hợp blocker P02 và dependency; so sánh khôi phục qua OANDA, nguồn miễn phí thay thế, exploratory riêng và chương trình prospective; soạn yêu cầu broker tiếng Anh và checklist PO_ACTION_REQUIRED cho MT5 Windows. Đề xuất GO/NO-GO, giữ trạng thái `DECISION_REQUIRED`. Chỉ lập hồ sơ quyết định; không gửi yêu cầu, lấy/mua dữ liệu, đổi preregistration, cấp M1 hoặc mở DEV/HOLDOUT.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-DATA-RECOVERY-001_DECISION_PACKAGE.md` | Mới | `38e35b69149e3d39677bac89432953c77d640923332c79c291287ce301c38dd0` |
| `CHANGELOG.md` | `aeab5d187b67e04b394c6644d1214ab4fd48dd289267985438c1a7b6c6018608` | Xem commit |

# [R1-FREE-DATA-001] 2026-12-15 — Đánh giá khả thi nguồn dữ liệu miễn phí thay thế

Đối chiếu Dukascopy, HistData và lịch kinh tế tự do; ghi nhận bốn lượt tải mẫu 2024/2025 bị Cloud egress proxy chặn trước khi nhận phản hồi từ nhà cung cấp (0 byte), nên không khẳng định chất lượng dữ liệu thực nghiệm. Đánh giá PIT, chi phí, khả năng tái sử dụng exporter/validator P01 và protocol riêng. Dừng `DECISION_REQUIRED`; không tải raw, mua dữ liệu, đổi preregistration hay chạy chiến lược.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-FREE-DATA-001_FEASIBILITY_REPORT.md` | Mới | `c280e2b7ed37438fb958a96899e2e9a75e523175374a388b73c522d7e5b5b244` |
| `CHANGELOG.md` | `dbd9d2a656e514d028ef099a89ec28d0450af5c27a7575ddf8cf9a91931d0ab1` | Xem commit |

# CHANGELOG — AI Trading Copilot

## [R1-COST-001] 2026-12-15 — Historical Cost & Contract Authority

Nghiên cứu nguồn chính thức OANDA Global Markets Limited cho `XAUUSD.sml` trên `OANDA_Global-Demo-1` theo `R1-DO-027`. Không có nguồn công khai/archive xác minh đầy đủ commission, fee, swap và MT5 contract specification có hiệu lực trong năm 2025; không suy diễn thông số 2026 cho 2025 và không tự cấp phép M1 fallback. Bàn giao `BLOCKED_DATA_AUTHORITY`, kiểm tra validator contract, chạy offline regression (`66 passed`), ghi `PO_ACTION_REQUIRED`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-COST-001_AUTHORITY_REPORT.md` | Mới | `d66f8be327e0bb49e9908ac5c5d82aee0c7298d6b4fb1c7b7dda727f56aad9d0` |
| `docs/reviews/R1_HISTORICAL_COST_AUTHORITY.json` | Mới | `2414c66b0158a907a3f45b40ba0008d870adc98c1d5c59c322176b687cfbea4d` |
| `docs/reviews/R1_SYMBOL_SPEC_AUTHORITY.json` | Mới | `3c33994c26f7ae2318e4d53f20d51fa6c4086bfeeca39d3b9c2ecc34741c59a2` |
| `docs/reviews/R1_COST_TEST_EVIDENCE.json` | Mới | `a6d1af0b7e8a3f24b48bdfd6145d23c6a361a164a91687e328119047af65626c` |
| `CHANGELOG.md` | `0dc40bd4b4af16df2fa364b8e82027750498ca19aaf3b4427bdf3e6715f53027` | Xem commit |

## [R1-CAL-001] 2026-12-15 — Historical Economic Calendar Authority

Đánh giá nguồn lịch USD miễn phí và PIT theo R1-DO-026. Không có nguồn được xác minh đủ điều kiện; không thu thập CSV và không gán `known_at_utc`. Bàn giao `BLOCKED_DATA_AUTHORITY`, inventory 365 ngày chưa đánh giá, static review exporter/validator, PO_ACTION_REQUIRED và bằng chứng kiểm tra offline.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-CAL-001_AUTHORITY_REPORT.md` | Mới | `ae2e358b2427d2a8e74dac4c1605c36835c0a8cb243f8d8f2f8743d54b940998` |
| `docs/reviews/R1_CALENDAR_AUTHORITY.json` | Mới | `e2d04317d59ed940209e4332d6872fa4e860471aae648c5d66b5f6780e6df1bf` |
| `docs/reviews/R1_CALENDAR_COVERAGE_INVENTORY.json` | Mới | `a1dbdf9f9070b1dd7ba00c5eb677d18d30f85016c1e0072b0f3a90cf41ed888f` |
| `docs/reviews/R1_CALENDAR_TEST_EVIDENCE.json` | Mới | `130894b1494eda93eeb6659f510cc606f7fb52d9cb1ab67ca8488e61b294ee58` |
| `CHANGELOG.md` | `1c087405dbe980e86ea2cbea2502de97d0a5bdc2` | Xem commit |

## [R1-DATA-003] 2026-12-15 — Probe lịch sử broker P02

Ghi nhận nghiệm thu tooling offline theo R1-DO-025. Bổ sung probe chỉ đọc, bằng chứng tổng hợp và manifest chưa xuất. Dừng ở BLOCKED_DATA_AUTHORITY do thiếu bằng chứng độ phủ, timestamp và authority hợp lệ.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `docs/reviews/R1-DATA-003_ACQUISITION_REPORT.md` | Mới | 198177ec5bb3e745872774ce602614b6358b627dd9e8ed7f5fd980c761e6b313 |
| `docs/reviews/R1_DATA_003_ACQUISITION_MANIFEST.json` | Mới | 194e9595cb7a287779df3a89b87a2d077d497964c06fb767f5ba4d0ddcd76ccc |
| `docs/reviews/R1_DATA_003_COVERAGE_INVENTORY.json` | Mới | 25d5ba0016c9e674be47acc3a5d870ba062d3b56f2cb5e5a7e381024c28b6f49 |
| `docs/reviews/R1_DATA_003_TEST_EVIDENCE.json` | Mới | c6070fd8e5c015ce378b0cff06fcc35fb37e952cc719b954816c0020c2c06fb4 |
| `docs/reviews/R1_DATA_PROBE_DIAGNOSTICS.json` | Mới | ca39d1754a32b45ed2956de7859fd71328850b435844a8bf6fe9a406fbdecf54 |
| `docs/reviews/R1_DATA_PROBE_SUMMARY.json` | Mới | 3a5a11aee143810267b52ba816f9d8790b30eadd489b1dcf2ec41de7152e7d8f |
| `docs/reviews/R1_SESSION_EVIDENCE_DRAFT.json` | Mới | 9e819a6ab631891c465d41a6a29c8fed085d65e52d9e0400c4c4ed8d169cc6a8 |
| `docs/reviews/R1_TIMESTAMP_AUTHORITY.json` | Mới | 40719c4d2b61bfde00ea08073577861c481217d5f411b6a0773142f712b710fc |
| `docs/superpowers/plans/2026-12-15-r1-data-003.md` | Mới | fa3e294f3d1f3c28c19e4c4f2a96bb48976b8685320437f12445ee7ab282e4b7 |
| `tests/test_r1_historical_probe.py` | Mới | 9efbd1da4dceaa45d0e919c6400803429db26646d326c71154084d8c20715b45 |
| `tools/r1_probe_historical_availability.py` | Mới | a09371e69437f033c04aec2843c31ba4f728ac4b05bca4dfad391b2a8d5e4a3a |
| `CHANGELOG.md` | 7c11b5e0b804601d8d8e372f6488f4e8872122dfa454335edadaa16b7cf1ce6e | Xem commit |

## [R1-DATA-002-R11-QA-REPORT] 2026-12-15 — Bàn giao verdict P01

Bàn giao báo cáo độc lập, ma trận P01 và giới hạn xác minh dữ liệu thật tại P02. Commit bằng chứng QA `7c2ae4d7ca5394880e168c5b3d28deef5977b9a4`.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `docs/reviews/R1-DATA-002-R11_QA_REPORT.md` | Mới | 5ae0a7765d2a68600ec8a676840adb66ba6354763d3e2105e50da27b8bfd9d2d |
| `CHANGELOG.md` | 49e940aee4834e5e5a27a9149f97948d6850b21309478a96f9c6a9c385be2609 | Xem commit |

## [R1-DATA-002-R11-QA] 2026-12-15 — Bằng chứng kiểm toán độc lập

Bổ sung vector tổng hợp cho toàn tập spread, tập con, sequence và thứ tự. Ghi kết quả regression, baseline và registry. QA xác minh R10-QA-F01 trong phạm vi công cụ offline.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `tests/test_r1_data_r11_independent_qa.py` | Mới | 1fa57cb0898f27300fa4c2f904901490d2a21c7a2f11c04b05114225992ef18b |
| `docs/reviews/R1-DATA-002-R11_QA_TEST_EVIDENCE.json` | Mới | 562516b7303c572c2318cba790fe36e1d2311d5bfaa3d14e8a933543f9e54df8 |
| `docs/reviews/R1-DATA-002-R11_QA_INTEGRITY.json` | Mới | b1ba35dcab3b6e498ff4217baaf2fddf8332941ddf038a72f7c2a92bbfdd2add |
| `CHANGELOG.md` | c98a4390eafbff7bcc1bcc9d6406747e510bebd97e4a62791b9ede8c61d9dfb8 | Xem commit |

Định dạng: mỗi mục ghi ngày, task ID, file đổi, lý do và hash trước/sau (nếu là file đóng băng hoặc baseline).

## [R1-DATA-002-R11] 2026-12-15 — Approved Spread Sample Completeness

Theo R1-DO-023, yêu cầu tập source sequence của bảng spread bằng toàn bộ tập mẫu nguồn đã đăng ký. Từ chối thiếu, thừa hoặc tái sử dụng sequence trước khi kiểm count và median. Chuyển strict xfail R10 thành test bắt buộc và bổ sung đối chứng toàn tập, tập con bất lợi, đảo thứ tự và sequence tái sử dụng. Báo cáo tại `docs/reviews/R1-DATA-002-R11_REMEDIATION_REPORT.md`.

SHA-256 blob Git chuẩn hóa LF.

| File | Trước | Sau |
|---|---|---|
| `tools/r1_data_validator.py` | 476aed98441ee62f03ec9d26213bd17be87f3f643f7aa45508a6c5783c21875c | 0a91a23f60255a7dab8267637d58bf38b9a2e65eb0f8a299b07d7503a8ebaf0d |
| `tests/test_r1_data_r10_independent_qa.py` | 5142e6a0aadaf2f04a6d99f9d266221a8675fc8396714679e1b4ad2e13a5dc62 | 49705b3ea964bbc273331506931b26a0685ce6ddece71e97f5e18e95c78afd4f |
| `CHANGELOG.md` | f93d5ec9a814211df62f9157e84c8c9fd60acd3d6b8d469040a31a856202c249 | Xem commit |
| `docs/reviews/R1-DATA-002-R11_REMEDIATION_REPORT.md` | Mới | Xem commit |

## [R1-DATA-002-R10-QA-REPORT] 2026-12-15 — Bàn giao báo cáo độc lập

Bàn giao verdict REMEDIATION_REQUIRED cho Decision Owner. P01 chờ quyết định.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `docs/reviews/R1-DATA-002-R10_QA_REPORT.md` | Mới | `196455700b7588bb47f99092c4658233186440b272965c9dbb27977f2ff2b8c7` |
| `CHANGELOG.md` | `25ccf06b223c713a5633bd0fde7bf4f2c90193d38b01de7ccea4e6e70ea942a3` | Xem commit |

## [R1-DATA-002-R10-QA] 2026-12-15 — Bằng chứng kiểm toán đóng finding

Theo R1-DO-022, kiểm bảy ca R9 và bổ sung đối chứng chọn mẫu spread. Verdict REMEDIATION_REQUIRED. Không sửa production hoặc authority.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `tests/test_r1_data_r10_independent_qa.py` | Mới | `5142e6a0aadaf2f04a6d99f9d266221a8675fc8396714679e1b4ad2e13a5dc62` |
| `docs/reviews/R1-DATA-002-R10_QA_TEST_EVIDENCE.json` | Mới | `ed12482298d44c3adb9595021561268cbe2547de06dc6f30c4da86c7fff1888e` |
| `docs/reviews/R1-DATA-002-R10_QA_INTEGRITY.json` | Mới | `86bb371f38dff9e330ac74a03703d250233e906a38549512b4a6a7b6461630b4` |
| `CHANGELOG.md` | `40117cbcb32f60b5ea09a40f18b759fdd7db8a7cbb20ad73f8ad8c66574039fe` | Xem commit |

## [R1-DATA-002-R10] 2026-12-15 — Strict Spread Source Binding

Theo R1-DO-021, ràng buộc mọi phép đo spread với sequence, timestamp và Bid/Ask trong nguồn có hash thuộc registry DO. Tính lại count và median từ các phép đo đã xác minh. Cập nhật fixture tổng hợp và chuyển 7 strict xfail R9 thành test bắt buộc. Báo cáo tại `docs/reviews/R1-DATA-002-R10_REMEDIATION_REPORT.md`.

SHA-256 blob Git chuẩn hóa LF.

| File | Trước | Sau |
|---|---|---|
| `tools/r1_data_validator.py` | d2c8d9513592172256c49e4d222671e8efef269a158c0831efa7158ca54dadbb | 476aed98441ee62f03ec9d26213bd17be87f3f643f7aa45508a6c5783c21875c |
| `tests/test_r1_data_export.py` | 713f7c079cfe830a2f2c87c19c5be2e076c404e37f53fcc7fc6744e1fdd8c7bb | c3e774a0dfdbafda1f8aaef505d0d205dbf375345dbb9a7cc17e02ebe1b16a11 |
| `tests/test_r1_data_r7_independent_qa.py` | 16da4790d644fc7c2e66b5c16dc18cb939b2c078e2ea3161e2cdcf2600348cec | 47325246dcbc51666e7895848a78775ef263f09e34ebd6f8e6b4a80a52fd5275 |
| `tests/test_r1_data_r8_independent_qa.py` | 172bfa2126dc99550e2726cf1fb45746643a3642817fc6beb555e5863ce691b2 | 3974c365d0eff45be2de4c06d0536806f60ae25f30910f58c8d4f0ea6052a333 |
| `tests/test_r1_data_r9_independent_qa.py` | fd14eb0a4c4580bba9302ae4a5c8e278a199cdda8451533c2dec9b76a56b79db | f1d0892e3bb0a9209cdac2236d385c1d5dd886ee370ef30e8c7188d6ab4b24ff |
| `CHANGELOG.md` | 58c78a1237e1e3d94f35869a8d80d59ed28e6a7245c714c5f0034940fc547158 | Xem commit |
| `docs/reviews/R1-DATA-002-R10_REMEDIATION_REPORT.md` | Mới | Xem commit |

## [R1-DATA-002-R9-QA-REPORT] 2026-12-15 — Bàn giao báo cáo độc lập

Bàn giao verdict REMEDIATION_REQUIRED cho Decision Owner. P01 chờ quyết định.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `docs/reviews/R1-DATA-002-R9_QA_REPORT.md` | Mới | `ddca5866e889a371fffb4455ee29faefa89a6b0c11990ad2f0e074aabe0c444f` |
| `CHANGELOG.md` | `c91d57f5b5a851d96d54929b10f78c089c39d3589497f06a22c3eae8a8b4fcd1` | Xem commit |

## [R1-DATA-002-R9-QA] 2026-12-15 — Bằng chứng kiểm toán có trọng tâm

Theo R1-DO-020, kiểm lại bốn finding R8 và bổ sung ca nguồn spread sai. Verdict REMEDIATION_REQUIRED. Không sửa production hoặc authority.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `tests/test_r1_data_r9_independent_qa.py` | Mới | `fd14eb0a4c4580bba9302ae4a5c8e278a199cdda8451533c2dec9b76a56b79db` |
| `docs/reviews/R1-DATA-002-R9_QA_TEST_EVIDENCE.json` | Mới | `c3dbacea7216cfaa76c8b4dca2bb69cb7969135e3c750d12206ea1d57c80225a` |
| `docs/reviews/R1-DATA-002-R9_QA_INTEGRITY.json` | Mới | `43d067801b9894650542605619e919a1fec6d87874814a6c634856bc8169ebcf` |
| `CHANGELOG.md` | `580b72da33197604c2853f4a3c0d60a0f13d6c3f03b4e37f924a1a0881f2e1f4` | Xem commit |

## [R1-DATA-002-R9] 2026-12-15 — Focused QA Closure

Theo R1-DO-019, sửa coverage H1 W=4, kiểm định danh độc lập cho spread trùng, dùng chung Calendar PIT và ràng buộc ngoại lệ session với registry DO. Chuyển bốn xfail thành test bắt buộc. Registry thực giữ rỗng. Báo cáo tại `docs/reviews/R1-DATA-002-R9_REMEDIATION_REPORT.md`.

SHA-256 blob Git chuẩn hóa LF.

| File | Trước | Sau |
|---|---|---|
| `tools/r1_data_validator.py` | `7b75639197f1a3f9ece5ba425ef50a0bb06c83cbfa94d39d04a771d351345b70` | `d2c8d9513592172256c49e4d222671e8efef269a158c0831efa7158ca54dadbb` |
| `tools/r1_mt5_data_export.py` | `4fb534f62cdeee54171660b23f98da6765f06a6f5aaec4377e6add8a6f19e9b1` | `3a6cff59ad6b6adeb43c9dd7ed38f22d3a6abb198b2b9766fa10bd0ddcbf9d2c` |
| `tests/test_r1_data_export.py` | `f8c967ff399b6d0fc64b7cbfa4ba135a1b7595eccd3bc101daa697ae185f20fe` | `713f7c079cfe830a2f2c87c19c5be2e076c404e37f53fcc7fc6744e1fdd8c7bb` |
| `tests/test_r1_data_r7_independent_qa.py` | `157d596f1930c3e17862ee4979d2328c8b2f9bfcfe239b8572130062ed0a264b` | `16da4790d644fc7c2e66b5c16dc18cb939b2c078e2ea3161e2cdcf2600348cec` |
| `tests/test_r1_data_r8_independent_qa.py` | `d2a2b4b12f313944b434bed04df318a0265bfff7eadcbde2ae827f89dda905c7` | `172bfa2126dc99550e2726cf1fb45746643a3642817fc6beb555e5863ce691b2` |
| `CHANGELOG.md` | `bae3d6fa0b28080843911f8f48d991b4ce9cb45df1e3ed479d1c5db9d398f68c` | Xem commit |
| `docs/reviews/R1-DATA-002-R9_REMEDIATION_REPORT.md` | Mới | Xem commit |


## [R1-DATA-002-R8-QA-REPORT] 2026-12-15 — Bàn giao báo cáo độc lập

Bàn giao verdict REMEDIATION_REQUIRED cho Decision Owner. Bốn finding còn mở để xem xét, P01 chưa nghiệm thu.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `docs/reviews/R1-DATA-002-R8_QA_REPORT.md` | Mới | `ef43626397a276f0eb0beef4f01ab2b8a71fbfce30edbfcc07bff35d49c424db` |
| `CHANGELOG.md` | `bf149dbfd5e921f7223bc45119c4076339c7ee458b17bbe8ef9f33ee718dba6a` | Xem commit |

## [R1-DATA-002-R8-QA] 2026-12-15 — Bằng chứng tái kiểm toán

Theo R1-DO-018, bổ sung test độc lập, kết quả regression và kiểm toàn vẹn tại candidate R8. Verdict REMEDIATION_REQUIRED. Không sửa production hoặc authority.

| File | SHA-256 trước | SHA-256 sau (blob LF) |
|---|---|---|
| `tests/test_r1_data_r8_independent_qa.py` | Mới | `d2a2b4b12f313944b434bed04df318a0265bfff7eadcbde2ae827f89dda905c7` |
| `docs/reviews/R1-DATA-002-R8_QA_TEST_EVIDENCE.json` | Mới | `2e8ba2c08b849c2f194fa7a99f529b7a7cb3281b24775c5e2b9f85e35d4c0914` |
| `docs/reviews/R1-DATA-002-R8_QA_INTEGRITY.json` | Mới | `0ec3f1ec2209b85469ec9f49f99b414abae65f28fa15d9b5ac03810b1b1355e6` |
| `CHANGELOG.md` | `43a2a318b955548d93ec2d9b4c029c466c00037748f8f6f402994fa137aba83f` | Xem commit |

## [R1-DATA-002-R8] 2026-12-15 — Authority Contract & QA Closure

Theo R1-DO-017, kiểm coverage theo giờ đóng, khóa evidence lịch sử và accounting, tách registry M1, tái tính spread từ quote và xác minh authority trước export/resume. Bỏ đánh dấu xfail khi các ca R7 trở thành hồi quy bắt buộc. Regression toàn bộ: `100 passed`. Báo cáo tại `docs/reviews/R1-DATA-002-R8_REMEDIATION_REPORT.md`. Chưa nghiệm thu P01.

SHA-256 dưới đây tính trên blob Git chuẩn hóa LF.

| File | Trước | Sau |
|---|---|---|
| `tools/r1_data_validator.py` | `02193443b7b32a46d545b3e8ec1734d3db4dbda53fefc16deb8984217e274b21` | `7b75639197f1a3f9ece5ba425ef50a0bb06c83cbfa94d39d04a771d351345b70` |
| `tools/r1_mt5_data_export.py` | `8cc32a8e199d2255adba40faf8160978a0b7dc45af19284401d5a9b78823ceb2` | `4fb534f62cdeee54171660b23f98da6765f06a6f5aaec4377e6add8a6f19e9b1` |
| `tests/test_r1_data_export.py` | `0b77289521f88f76e7fc2dc1cb28fe7acee61c87e8f4d2610d7b94eba7b17da9` | `f8c967ff399b6d0fc64b7cbfa4ba135a1b7595eccd3bc101daa697ae185f20fe` |
| `tests/test_r1_data_r6_independent_qa.py` | `4220b1749398d34de1219de1d9dfc8ac0fff95b51cdda010dcbce0d86ee61b1d` | `7acca99d0c8c80d10a4437e89504a3e4197423b10b9f298fa129516465c54777` |
| `tests/test_r1_data_r7_independent_qa.py` | `68798146288b64f6890fa5cdeee41bd6d36a0db637a537146e37b12476c8d59e` | `157d596f1930c3e17862ee4979d2328c8b2f9bfcfe239b8572130062ed0a264b` |
| `docs/superpowers/plans/2026-12-15-r1-data-002-r8.md` | `Mới` | `00a917463fbf1c3350ef71d89437d335cd8cf6bdf0f2ed6c324a243d90936926` |
| `CHANGELOG.md` | `088cdc0c6832e30451f6ce02ce9b1ee93fa94e53d4886c8a836ebaa025ac790f` | Xem commit |
| `docs/reviews/R1-DATA-002-R8_REMEDIATION_REPORT.md` | Mới | Xem commit |


## [R1-DATA-002-R7-QA-REPORT] 2026-12-15 — Bàn giao tái kiểm toán

Báo cáo `REMEDIATION_REQUIRED` tại target `faecc3a`, bằng chứng tại `e9861b3`. Không mở Data Readiness hoặc các pha sau.

| File | SHA-256 trước | SHA-256 sau (LF) |
|---|---|---|
| `docs/reviews/R1-DATA-002-R7_QA_REPORT.md` | Mới | `c35fd5848bbe3e82913154b6053147921a88f007e4a9f1305b57cf2c2d3b2e9e` |
| `CHANGELOG.md` | `dde18f400473484a993c59e376abb8ae9be1a1eedafeb462681add0d1c7ef100` | Xem commit |

## [R1-DATA-002-R7-QA] 2026-12-15 — Bằng chứng tái kiểm toán

Thêm test đối nghịch tại target `faecc3a` và bằng chứng regression `87 passed, 9 xfailed`. Các ca xfail ghi nhận lỗi đã tái hiện. Không đổi production hoặc authority.

| File | SHA-256 trước | SHA-256 sau (LF) |
|---|---|---|
| `tests/test_r1_data_r7_independent_qa.py` | Mới | `68798146288b64f6890fa5cdeee41bd6d36a0db637a537146e37b12476c8d59e` |
| `docs/reviews/R1-DATA-002-R7_QA_TEST_EVIDENCE.json` | Mới | `8fa74579a914bf2bdd7badee5da621866206125faa1b9dbb99a3b17b9cc3ecfd` |
| `docs/superpowers/plans/2026-12-15-r1-data-002-r7-independent-qa.md` | Mới | `877c6796390524e7702bc21e41645358c0e65948508f7d5bf9101c62ecad4579` |
| `CHANGELOG.md` | `6b351535d04d9a2c69e5cacb78706567ed1223d4a6d2c91e767c5812c42122bf` | Xem commit |

## [R1-DATA-002-R7] 2026-12-15 — Independent QA Findings Remediation (`QA-F01`..`QA-F07`)

Base `10b3fecf58e77ed6c0fcfbfc442d5747f737d2b2`. Khắc phục toàn bộ 7 finding từ QA độc lập (`QA-F01`..`QA-F07`): ràng buộc schedule & early-close với session evidence (`QA-F01`), cô lập & chặn tick ngoài phiên làm nhiễm D1/M15 ATR (`QA-F02`), kiểm tra kỳ hiệu lực & identity trong evidence phí/spec (`QA-F03`), đối chiếu fetch/filter/written/readback trong validator (`QA-F04`), khóa trust boundary `REPO_TRUSTED_AUTHORITY_ROOT` (`docs/decisions`) & `REPO_APPROVED_BROKER_PROBE_SHA256S` (`QA-F05`), kiểm tra nguồn `spread_table_path` cho M1 (`QA-F06`), và bổ sung authority/session flags vào CLI exporter (`QA-F07`). Cả 8 ca `xfail(strict=True)` chuyển sang PASS; toàn bộ suite đạt `87 passed in 210.54s`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tools/r1_data_validator.py` | `373a6c6fc5c945718255b350a655c5533a49b9a31e8d74e9bd9b4b9737067500` | `02193443b7b32a46d545b3e8ec1734d3db4dbda53fefc16deb8984217e274b21` |
| `tools/r1_mt5_data_export.py` | `aecb66dbb8a445e63bf0fca1f7b2fe908b7ac47ad4ba2080bcc7bb871484c6f7` | `8cc32a8e199d2255adba40faf8160978a0b7dc45af19284401d5a9b78823ceb2` |
| `tests/test_r1_data_r6_independent_qa.py` | `4126e56b1f8e250cd0bca1f4ec543158bfb43f9af75a849b0a38025fb3e40f02` | `4220b1749398d34de1219de1d9dfc8ac0fff95b51cdda010dcbce0d86ee61b1d` |
| `tests/test_r1_data_export.py` | `e657177e0b219c630f2e2131f9f0bfb8e875b286881741a14c8fdc0d26b5f16a` | `0b77289521f88f76e7fc2dc1cb28fe7acee61c87e8f4d2610d7b94eba7b17da9` |
| `docs/reviews/R1-DATA-002-R7_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `b7b892ce62ebb36e14cba45b70a6ead63e9218fbebec433d258c31476b3debfb` | Xem commit |

## [R1-DATA-002-R6-QA-REPORT] 2026-12-15 — Bàn giao kiểm toán

Bàn giao báo cáo `REMEDIATION_REQUIRED` tại target `f3e73a4`, bằng chứng tại `dfbf3149`. SHA dưới đây dùng byte của blob Git sau chuẩn hóa LF. SHA evidence trong mục trước được tính trên file working tree CRLF, SHA blob chuẩn hóa được ghi tại đây.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/reviews/R1-DATA-002-R6_QA_REPORT.md` | Mới | `89df16f84454956f40ddd877259b609bc27a3b3938ca5de910e387c9ef45885b` |
| `docs/reviews/R1-DATA-002-R6_QA_TEST_EVIDENCE.json` | Xem mục trước | `d8644d9009fe4b8abd97f79c16b98f2a199ce61bc75970d55938396ea78f50aa` |
| `CHANGELOG.md` | `08ec2beac7a31c4466328c8d6a653a3431f0f41fcec835d5fb3ee9330b353489` | Xem commit |

## [R1-DATA-002-R6-QA] 2026-12-15 — Bằng chứng kiểm toán độc lập

Thêm vector tổng hợp và ca kiểm thử đối nghịch cho candidate `f3e73a4`. Regression có 78 PASS và 8 XFAIL nghiêm ngặt ghi nhận lỗi cần xử lý. Không thay production.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tests/test_r1_data_r6_independent_qa.py` | Mới | `4126e56b1f8e250cd0bca1f4ec543158bfb43f9af75a849b0a38025fb3e40f02` |
| `docs/reviews/R1-DATA-002-R6_QA_TEST_EVIDENCE.json` | Mới | `244be0870d1f14c7e0b2c86c68d63a5b8330d4fc7a455b9ba4c98bb21c782e15` |
| `CHANGELOG.md` | `84e464cc3adea5b0e7bc4a44fb42eb827dd3ac383328b238a4dab831a563a7f0` | Xem commit |

## [R1-DATA-002-R6-QA-PLAN] 2026-12-15 — Kế hoạch QA độc lập

Tạo kế hoạch đối chiếu candidate và các ranh giới kiểm toán, chưa thực thi QA. Kiểm tra: file đọc lại UTF-8, có target/base và các bước nghiệm thu.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `docs/superpowers/plans/2026-12-15-r1-data-002-r6-independent-qa.md` | Mới | `1bda5118f6285a42f9d2a2bd833ccab3568df9e02fc4cc81441ddf60f2e67cec` |
| `CHANGELOG.md` | `a3044f4cd73102c7a188a51208a5811ec00e56594dac52f154bce59e9faf476f` | Xem working tree |

## [R1-DATA-002-R6] 2026-12-15 — Session & Decision Boundary Correction (`R6-F01`..`R6-F02`)

Base `19dd12d68acf06f910e081fa93bc674ebc188399`. Sửa `_expected_d1_m15_buckets` theo NY DST, Sunday `18:00 NY` open, `early_close_times` và loại bỏ partial warm-up bars khỏi `complete_d1_set` (`R6-F01`); sửa Calendar PIT boundaries theo preregistration phủ H1 `W=2/3/4` (`[lo_dt, lo_dt+4h]`) và H2 closed `±30m` (`[06:30Z, 17:30Z]`) (`R6-F02`). Kết quả `python -B -m pytest -q -p no:cacheprovider tests/`: `65 passed in 119.59s`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tools/r1_data_validator.py` | `8cf484315c0b03f46841fb65a5d06913b41e98e00283b15183ff5af2de29d86e` | `373a6c6fc5c945718255b350a655c5533a49b9a31e8d74e9bd9b4b9737067500` |
| `tests/test_r1_data_export.py` | `7a704ff6f36f66448d05c577b4b9efb827c1ff1061d9a698d6fed45227a8b7a6` | `e657177e0b219c630f2e2131f9f0bfb8e875b286881741a14c8fdc0d26b5f16a` |
| `docs/reviews/R1-DATA-002-R6_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `18f658d565bc4deddc5dd98cd96f8d39e9c7dc80de2f6773408712881ae08921` | Xem commit |

## [R1-DATA-002-R5] 2026-12-15 — Data Readiness Contract (`R5-F01`..`R5-F05`)

Base `c4441ae0699adbda90376d75b6c9459a88567774`. Hoàn thiện Data Readiness Contract: ràng buộc `broker_probe_evidence` với `dataset_id`, `mode`, `acquisition_start/end`, `manifest_sha256` và `partition_hashes` (`R5-F01`), bổ sung `--trusted-authority-root`/`--broker-probe-json`/`--validation-mode` vào CLI (`R5-F02`), kiểm tra Calendar PIT tại decision windows H1/H2 (`R5-F03`), xác minh đủ 100% M15 buckets theo biên phiên `17:00 NY` thay cho heuristic đếm giờ (`R5-F04`), và ràng buộc M1 DO decision với `DECISION_OWNER` + `APPROVED` (`R5-F05`). Kết quả `python -B -m pytest -q -p no:cacheprovider tests/`: `63 passed in 111.76s`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tools/r1_data_validator.py` | `08666cb4451076861c67f6c65bdad12ae8df4cdd057394fb9039baeaa67f293b` | `8cf484315c0b03f46841fb65a5d06913b41e98e00283b15183ff5af2de29d86e` |
| `tests/test_r1_data_export.py` | `e9414c0b6ccc4b78871a2f2c84c0a09784f96aa7d507f0d987d0dd9f81d0ff0e` | `7a704ff6f36f66448d05c577b4b9efb827c1ff1061d9a698d6fed45227a8b7a6` |
| `docs/reviews/R1-DATA-002-R5_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `f254d6655ab0747df28df0d5682f68ce10f72b3a4ceef48e6223ac238fd598ff` | Xem commit |

## [R1-DATA-002-R4] 2026-12-15 — Evidence & Readiness Gate Hardening (`R4-F01`..`R4-F05`)

Base `01b2d915294ad49a091be9d095f1579e6ec87591`. Tách synthetic validation (`SYNTHETIC_VALIDATED_*`) khỏi actual Data Readiness và chặn tự khai báo `provenance_tier="BROKER_REAL"` (`R4-F01`), xác minh file/nội dung `no_event_evidence_path` (`R4-F02`), kiểm tra D1 completeness theo biên phiên `17:00 America/New_York` thay vì heuristic 12h/48 buckets (`R4-F03`), buộc `do_decision_path` M1 nằm trong `trusted_authority_root` ngoài `data_dir` (`R4-F04`), bắt buộc đủ 4 `authority_refs` và đối chiếu nội dung evidence JSON với manifest (`R4-F05`). Kết quả `python -B -m pytest -q -p no:cacheprovider tests/`: `57 passed in 122.69s`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tools/r1_data_validator.py` | `33bee20ce0d5d8d01787c8ea80667309cd6a92b5e090e9d04ba0577789584e00` | `08666cb4451076861c67f6c65bdad12ae8df4cdd057394fb9039baeaa67f293b` |
| `tests/test_r1_data_export.py` | `94f72706db50199e23dae38cbcf5af839b2ac17e1c8a0e2c71b0e4c261accc28` | `e9414c0b6ccc4b78871a2f2c84c0a09784f96aa7d507f0d987d0dd9f81d0ff0e` |
| `docs/reviews/R1-DATA-002-R4_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `28b7370b21645f793eebf332c35dbc62094d9b40e9e554e6c9ee54539ca1c579` | Xem commit |

## [R1-DATA-002-R3] 2026-12-15 — Data Integrity Remediation (`R3-F01`..`R3-F06`)

Base `8929014d54865dfa56d84dc37bd279b9c1dfe66e`. Bổ sung kiểm tra M1 completeness thực tế (`R3-F01`), kiểm tra toàn bộ D1/M15 warm-up và `prevClose` theo `session_authority` (`R3-F02`), chặn missing `known_at_utc` trên USD calendar rows / yêu cầu `no_event_evidence_sha256` / phủ đủ 365 ngày (`R3-F03`), đối chiếu `sha256_file` với `evidence_path` và kiểm tra file quyết định DO cho M1 (`R3-F04`), fail closed với `DST_FOLD_AMBIGUOUS` trong MQL5 (`R3-F05`), ràng buộc `requested_start_utc/end_utc`, `authority_refs` và `readiness_scope` phân biệt synthetic vs broker readiness (`R3-F06`). Kết quả `python -B -m pytest -q -p no:cacheprovider tests/`: `52 passed in 90.73s`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tools/r1_data_validator.py` | `d13f77404b4e2fb0dedd2c3faab8dff678f95d817fdeada17fe2c1a08fbcadd3` | `33bee20ce0d5d8d01787c8ea80667309cd6a92b5e090e9d04ba0577789584e00` |
| `tools/mql5/R1_ExportEconomicCalendar.mq5` | `bb2f518a6548acd374c2646d557204c9e06f3a799b278c7c04d49a73e539e68b` | `a09b9128521230840ccf8d5ff4b62b730e05758a457e54d32d7b045d401ed98c` |
| `tests/test_r1_data_export.py` | `84cdfc87416c8a9b4b167ce98509eff1f7196de765d61d6cddfd3791b73e755c` | `94f72706db50199e23dae38cbcf5af839b2ac17e1c8a0e2c71b0e4c261accc28` |
| `docs/reviews/R1-DATA-002-R3_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `feade44dd366de844f44e0bbd881cde97af832eae63ee6196965dfe94093f0fd` | Xem commit |

## [R1-DATA-002-R2] 2026-12-15 — Critical Data Remediation (`R2-F01`..`R2-F08`)

Base `3f7932a2ac9205ac490d0059dc834afb8b9ac519`. Sửa tận gốc Python MT5 UTC semantics (`R2-F01`), thay ngưỡng 245 ngày và positive control 15 rows/ngày bằng kiểm tra phiên/closed bars/execution windows/`prevClose`/Wilder ATR seeds (`R2-F02`), siết Calendar PIT chống hồi tố/no-event count trơ/Boolean-only (`R2-F03`), yêu cầu cost/spec thực + provenance + hash + effective period + M1 DO auth (`R2-F04`), kiểm tra metadata identity + session authority + partition bounds/mode/overlap/extra (`R2-F05`), khóa `XAUUSD.sml` + guard `ACCOUNT_COMPANY`/`ACCOUNT_CURRENCY` + DST ambiguity trong MQL5 (`R2-F06`), sửa CLI exit status `EMPTY_UNVERIFIED` và `--session-authority-json` (`R2-F07`), thêm `dataset_id`/`tz_mapping_hash`/`authority_refs` bất biến khi resume (`R2-F08`). Kết quả `python -B -m pytest -q -p no:cacheprovider tests/`: `46 passed in 43.41s`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `tools/r1_mt5_data_export.py` | `719babe92a981479f25c5aac564b939a9dbedbce0323ea786597241cbfa91e06` | `aecb66dbb8a445e63bf0fca1f7b2fe908b7ac47ad4ba2080bcc7bb871484c6f7` |
| `tools/r1_data_validator.py` | `582959aab5daf28994f4adc64511c6373e66c46b2f5093a33db569bd9eba161c` | `d13f77404b4e2fb0dedd2c3faab8dff678f95d817fdeada17fe2c1a08fbcadd3` |
| `tools/mql5/R1_ExportEconomicCalendar.mq5` | `ca833552d4dd5b0587eb103c3be4dcd9520cede5e859efff2fbdf4b939a6945a` | `bb2f518a6548acd374c2646d557204c9e06f3a799b278c7c04d49a73e539e68b` |
| `tests/test_r1_data_export.py` | `73cc0384d7d4b566d0a5f84930112c74795c0fd870020c106fad9b147577b65f` | `84cdfc87416c8a9b4b167ce98509eff1f7196de765d61d6cddfd3791b73e755c` |
| `docs/reviews/R1-DATA-002-R2_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `6c1694f969016685659f5845bb3118bd1bcc37e10ae03b71010ad9ef147a05b4` | Xem commit |

## [R1-DATA-002-R1] 2026-12-15 — Khắc phục F08–F16, PLAN-F01–04 và DO8-F01–04 trên pipeline dữ liệu R1

Base `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26`. Sửa timestamp/DST (`F08`), phân biệt API error / empty unverified / holiday (`F09`), chặn NaN/Inf/quote không hợp lệ/spread âm (`F10`), kiểm tra partition continuity/warm-up thực/coverage phiên (`F11`), thay boolean PIT bằng Calendar Authority Manifest (`F12`), khóa spec `XAUUSD.sml`/`USD` và kiểm tra cost/M1 spread (`F13`, `PLAN-F03`), đối chiếu row count + readback (`F14`), bảo vệ metadata khi resume (`F15`), sửa `R1_ExportEconomicCalendar.mq5` (`F16`, `PLAN-F01`, `PLAN-F02`) và `.gitignore`/path safety (`PLAN-F04`). Kết quả `python -B -m pytest -q -p no:cacheprovider tests/`: `36 passed in 15.32s`. Giữ nguyên baseline đóng băng và trạng thái `DATA_PARTIAL`.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `.gitignore` | `64f3ca99bd232f8563bad7d45387cb7ce911ddea676e6476ed3388043b6d0832` | `5f9ed0d3c06c6a5b02b3c6f065fa9d6fe94286679038d8d2e98243edf3787ca5` |
| `tools/r1_mt5_data_export.py` | `ad09141adae3d39b3b06f72b3c8945c6fe3195daa40f0efb76cf342ae1761585` | `719babe92a981479f25c5aac564b939a9dbedbce0323ea786597241cbfa91e06` |
| `tools/r1_data_validator.py` | `e6be762fb5b5f13c59cd85c2bc781c802c44399ab9577d694a0328260a12bf32` | `582959aab5daf28994f4adc64511c6373e66c46b2f5093a33db569bd9eba161c` |
| `tools/mql5/R1_ExportEconomicCalendar.mq5` | `55482353ef87b1a3cb8c60e560dc2930b4a80c0aa41211a4c8ff8bb75207acb5` | `ca833552d4dd5b0587eb103c3be4dcd9520cede5e859efff2fbdf4b939a6945a` |
| `tests/test_r1_data_export.py` | `6dbad4b01407af805b2febe6b74fcbc130184cf4a85f2c5192fefc0adf988ba0` | `73cc0384d7d4b566d0a5f84930112c74795c0fd870020c106fad9b147577b65f` |
| `docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md` | Mới | Xem báo cáo |
| `CHANGELOG.md` | `5dbc89d7b3379d50db2c353c2c2f9570a77ffbbb5dce0a2c3daca8402cdfab99` | Xem commit |

## [R1-DOCS-001] 2026-12-14 — Bàn giao kế hoạch R1 để Tech Lead review

Base `5f865740afe0746d26d5a3651750f440cb8eefac`. Thêm kế hoạch, kiến trúc, catalog và rủi ro để điều phối từ remediation tới kết luận. Cập nhật điều hướng README và mapping roadmap. Giữ nguyên mã, authority, gates và quyền thực thi.

Kiểm tra tài liệu bằng Python trên nội dung UTF-8 gồm liên kết local, cấu trúc và chu trình các đồ thị, 15 pha, 17 lớp, 28 rủi ro, 6 planning findings, 9 finding F08–F16, 40 ID khớp thứ tự §6 và ba hash baseline. Không chạy engine hoặc terminal. Hash cuối của CHANGELOG nằm trong báo cáo Git riêng để tránh tự tham chiếu.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| README.md | 91dfc83897ba7fc1b942421a262a98f6e4e1367a14d19513d03f9a2de068b610 | 120cfafd611e19a7fd465b97c293228def769f6b851525e42001541f2dea1707 |
| docs/research/R1_MASTER_IMPLEMENTATION_PLAN.md | Mới | ef233fcd93a08561671c1d0de936a8704ca1bee98c17cd5ef106b1d5d839f4a8 |
| docs/research/R1_SYSTEM_ARCHITECTURE.md | Mới | b8e3bbd2c1847204cb2bd20a43ab798db57e48f479e4e00fe4ab30f2c8840183 |
| docs/research/R1_TASK_BREAKDOWN.md | Mới | 9e2cedc876380f8a6e6e56c3456704afa7c1f23165eae68cc7f04cf80fb7616e |
| docs/research/R1_RISK_REGISTER.md | Mới | 703bad356d30dcf8e15659c21f72d079cb443954ffcd11372fc9b0c5a6d05ae9 |
| docs/research/R1_ROADMAP.md | 81e34c73c6d24ecc71f33e3c51a0059dfa2860a737d7a866bb7839d77b5b52a5 | 3bbb6cee22357331c6fa542d9ec850a7b917d5bad15748cf9c08699349b88ec9 |
| CHANGELOG.md | db361f124c0bfab27af6778bb300713b177ec7e0b93f8cb29a411ff76fb33a56 | Xem bàn giao |

## [GD0-INIT-002] 2026-11-30 — Xác minh và đóng băng baseline

### Thêm
- `docs/decisions/GD0-DEC-001.md` — quyết định của PO: repository PUBLIC; cho phép công khai mã chiến lược và preset A/B; MT5/broker PENDING.
- `docs/reviews/GD0-INIT-002_handover.md` — hồ sơ bàn giao GD0-INIT-002.
- `CHANGELOG.md` — file này.

### Đổi
- `AGENTS.md` — bổ sung tóm tắt 7 nguyên tắc bắt buộc; bổ sung yêu cầu changelog và bằng chứng kiểm thử; cập nhật quy tắc Git theo GD0-DEC-001; thêm quy tắc không tự chuyển task khi chưa được nghiệm thu.
- `README.md` — cập nhật trạng thái, thêm `docs/decisions/`, `CHANGELOG.md`, `reports/summary/`, trạng thái broker PENDING.
- `.gitignore` — thu hẹp các mẫu loại trừ để không loại nhầm source code (bỏ mẫu quá rộng như `*secret*`, `credentials*`, `*chat_id*`); cho phép `reports/summary/`; giữ nguyên loại trừ data thô, log, credentials, token, `.ex4`/`.ex5`, cache.
- `docs/reviews/GD0-INIT-001_handover.md` — ẩn đường dẫn cá nhân có tên người dùng.

### Không đổi
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` — SHA-256 `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` (không đổi).
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` — SHA-256 `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` (không đổi).
- `configs/02_CONFIG_PRESETS.json` — SHA-256 `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` (không đổi).

## [GD0-INIT-001] 2026-11-30 — Khởi tạo môi trường và baseline

### Thêm
- Cấu trúc thư mục dự án (`docs/`, `baseline/`, `src/`, `configs/`, `tools/`, `tests/`, `data/`, `reports/`).
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`, `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`, `configs/02_CONFIG_PRESETS.json` — bản sao nguyên gốc từ `Leader_GD0_package.zip`.
- `docs/requirements/00_PROMPT_LEADER_GD0.md`, `docs/requirements/01_BOI_CANH_DU_AN.md` — tài liệu nguồn.
- `baseline/SHA256SUMS.txt`, `README.md`, `AGENTS.md`, `.gitignore`, `docs/reviews/GD0-INIT-001_handover.md`.
- Repository Git local trên nhánh `main`, remote `origin`.

## [GD1-POSTMORTEM-001] 2026-12-03 — Hoàn tất hồ sơ quyết định DỪNG

- Ghi nguyên văn quyết định PO, đối chiếu sáu lượt lưu sẵn, kết luận K1 và lưu Đề xuất 1. PR #1 và PR #2 xác nhận Draft. Phạm vi commit chỉ gồm tài liệu đóng kỳ và ba hồ sơ đối soát/checklist trực tiếp.
- Kiểm 884 vị thế, 3.536 deal, khóa SIGNAL/BAR và ATR, 30 ô tháng, hai phương pháp điều chỉnh chi phí và ba hash baseline.
- `docs/DECISIONS.md` SHA-256 `323daf230b3a5a1b31cf8c00553168e36453b189332b2f052b25f6e4be438f93`.
- `docs/TASKS.md` SHA-256 `609919d39088f8ab80ae64b40926d7faabf87681de7c27b6c57f39f4bb75fe68`.
- `docs/gates/GD1_GATE_1.md` SHA-256 `d01773f8d7fd94e131be077f3939523a60e880a1ac9168d9b3fe08987bb114b2`.
- `docs/gates/GD1_POSTMORTEM.md` SHA-256 `8ae004d27608c70d10a1ff607f58d424af85d57fdf28a7c55a1b59c5a7cf44e5`.
- `docs/proposals/MANUAL_TRADING_RISK_JOURNAL.md` SHA-256 `ed79ceb82b70b1e6d866383b5aca12d68a5ab6858c4c195939ec460cf2856b3e`.

## [EXP-010] 2026-12-15 — HistData source adapter

- Ghi nhận protocol v1.1 được chấp nhận có điều kiện theo R1-DO-035 và clarification/authorization R1-DO-036; hash protocol xác nhận `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907`.
- Thêm HistData ZIP/ASCII streaming adapter, exact Decimal parsing, raw timestamp/physical row provenance, archive integrity/path validation, manifest, free-flow URL download và resume conflict guard; thêm synthetic tests và implementation report.
- Không tải raw archive, không sửa protocol/P01/R1 production tooling, không chạy backtest/DEV/HOLDOUT. Base hash: `eac72958e4ec5acbb5c2c5ddcd30811c5dace756`.

## [EXP-010-R1] 2026-12-15 — HistData adapter hardening

- Theo R1-DO-037: chuyển parser sang định dạng timestamp nguồn `YYYYMMDD HHMMSSNNN`, bounded-memory validation, tải atomic/no-overwrite, manifest provenance/hash/schema/month/counters và resume fail-closed.
- Thêm mocked GET/POST/HTTP, ZIP, status, month-boundary, empty archive và manifest tests. Không có raw pilot ZIP để smoke test; không tải archive mới. Protocol/P01/R1 tooling không đổi.

# [EXP-010-R1-QA] 2026-12-15 — Independent HistData adapter QA

Theo R1-DO-038, bổ sung adversarial QA tổng hợp và báo cáo độc lập. Ghi nhận blank-only CSV, resume không khóa phiên bản parser/schema, redirect chưa kiểm soát đích cuối và giới hạn duplicate chỉ liền kề. Focused unittest pass; full regression bị chặn do thiếu pytest. Không sửa implementation/protocol/P01, không tải raw hay backtest.

| File | Thay đổi |
|---|---|
| `tests/test_exp010_r1_independent_qa.py` | Thêm 6 probe QA độc lập |
| `docs/reviews/EXP-010-R1_QA_REPORT.md` | Findings, scope, verdict và evidence |
| `CHANGELOG.md` | Ghi nhận bàn giao QA |

## [EXP-010-R1-QA-R1] 2026-12-15 — Xác minh độc lập trên Windows

Rà soát lại tại Windows/Python 3.13.1 với pytest 8.3.4. Cập nhật evidence thành **focused 16 passed, 1 skipped; full suite 198 passed, 1 skipped**. Skip symlink do tài khoản thiếu quyền tạo symbolic link (`WinError 1314`); cleanup callback pytest phát `PermissionError` sau khi suite đã kết thúc thành công. Bổ sung probe synthetic xác nhận adapter chưa áp external-storage guard cho destination do caller chọn. Verdict vẫn `REMEDIATION_REQUIRED`. Không sửa adapter/protocol/P01, không tải raw.

| File | Thay đổi |
|---|---|
| `tests/test_exp010_r1_independent_qa.py` | Skip rõ ràng khi Windows không cấp quyền symlink; thêm probe arbitrary destination |
| `docs/reviews/EXP-010-R1_QA_REPORT.md` | Ghi lại findings/evidence trên môi trường Windows |
| `CHANGELOG.md` | Cập nhật kết quả kiểm chứng và giới hạn môi trường |

## [EXP-010-R2] 2026-12-15 — HistData Adapter Integrity

Theo R1-DO-039, xử lý sáu finding QA. Focused 19 passed, 1 skipped. Full regression 201 passed, 1 skipped. Skip do quyền symbolic link Windows. Pytest có lỗi cleanup khi thoát, exit code 0.

SHA-256 dưới đây tính trên Git blob, trước và sau thay đổi. Không thay đổi protocol khóa, P01/R1 tooling hoặc baseline.

| File | Lý do | Trước | Sau |
|---|---|---|---|
| src/exploratory/histdata/adapter.py | Khắc phục sáu finding, khóa provenance và external storage | 2ba7e1589989c16d6932b18f087b70fb23a2ea3d0a53bd77ffcdaef597f7651a | 9292dc4d3f893507b860c8a55e95cdbf8306b3e1f2c2f999381c1bc1ac6d5a81 |
| tests/test_exp010_histdata.py | Kiểm tra hợp đồng và manifest | b36bd159bcd53fc647dd023a436a7414a82b2ecf64d8100180f8382f3cad778d | 77ffa5102f8c30350b7d0b7d7109be01ab336550da9cbdba323b02494416761b |
| tests/test_exp010_r1_independent_qa.py | Chuyển probe thành regression và bổ sung kiểm thử đối kháng | b2b5297d7c3e7177a56c317c3edd975705ad4dc9057327f5fabfc880c64efc02 | 964bd8881e8517a727dfc7661c1fd428f63a9f7c1ad4b967441fae8d3f063f65 |
| docs/reviews/EXP-010-R2_REMEDIATION_REPORT.md | Báo cáo khắc phục | Chưa có | b1612081b11155eb1bc840d8770ffbbb02b4c847b53191f695a31e5326584d9e |
| docs/reviews/EXP-010-R2_TEST_EVIDENCE.md | Bằng chứng focused và full regression | Chưa có | aa35bd769f738e9f92bec1164fc7efb3c41195947b5635d605c2fbbe98570def |

CHANGELOG.md ghi nhận mục bàn giao này. SHA-256 trước thay đổi là d412221c8c6695f6f124129b65e5dbe1faa60eb02a3dcb46f595cb296e1019b2. SHA-256 sau thay đổi có thể kiểm tra từ Git blob của commit bàn giao, vì nội dung file không thể chứa hash đầy đủ của chính nó.

## [EXP-010-R2-QA] 2026-12-15 — Xác minh độc lập adapter

Theo R1-DO-040, kiểm sáu finding R1 tại candidate `b46af25631eb4f5a52c6044148454784e95564dc`. Probe offline 30 tháng chạy được. Phát hiện hai vấn đề chặn về binding khi file bị thay giữa các lượt đọc và kiểm tra HTTP Content-Length. Verdict `REMEDIATION_REQUIRED`. Focused 30 passed, 1 skipped, 3 xfailed; full 212 passed, 1 skipped, 3 xfailed, exit 0. Chạy riêng ba probe lỗi với `--runxfail` trả exit 1. Không sửa implementation, protocol, P01/R1 tooling hoặc baseline, không mở EXP-020.

SHA-256 tính trên Git blob với LF.

| File | Lý do | Trước | Sau |
|---|---|---|---|
| `tests/test_exp010_r2_final_qa.py` | Probe đối kháng và 30 tháng tổng hợp | Chưa có | `78eb98a0880159236d443ee209d650a4073ac88a1dab9eb161aa07cd82491b47` |
| `docs/reviews/EXP-010-R2_QA_REPORT.md` | Ma trận nghiệm thu và finding | Chưa có | `46d7853db1cf8cabb3b4ed9eea659e52ed5b7ad4111bbf586b1e1806866d8fb0` |
| `docs/reviews/EXP-010-R2_QA_TEST_EVIDENCE.md` | Lệnh, exit code và cảnh báo | Chưa có | `494da918f9e7acb537b51440269218145482e8ccc6d4e76c2be9a4416077fc57` |

SHA-256 của `CHANGELOG.md` trước thay đổi là `19743528a627925597d287bafbd974c219dcab054c15d6cc1e117b3fcced90f7`. Hash sau thay đổi có thể tính từ Git blob của commit bàn giao.

## [EXP-010-R3] 2026-12-15 — Archive & HTTP Integrity

Theo R1-DO-041, xử lý QA-01 và QA-02. Focused 46 passed, 1 skipped. Full regression 228 passed, 1 skipped, exit 0. Pytest có lỗi cleanup khi thoát Windows.

SHA-256 tính theo Git blob trước và sau thay đổi.

| File | Lý do | Trước | Sau |
|---|---|---|---|
| src/exploratory/histdata/adapter.py | Snapshot và kiểm tra độ dài HTTP | 9292dc4d3f893507b860c8a55e95cdbf8306b3e1f2c2f999381c1bc1ac6d5a81 | 3b62c1035a2c7ba03a453f0b1c1065d98dffb274b74d30012817dd4fa8752858 |
| tests/test_exp010_r2_final_qa.py | Chuyển xfail thành regression và thêm probe | 78eb98a0880159236d443ee209d650a4073ac88a1dab9eb161aa07cd82491b47 | cd6c8ab29d568d6f51203503447e169f305a5bffe46796e7f2abbf7553bea5c4 |
| docs/reviews/EXP-010-R3_REMEDIATION_REPORT.md | Báo cáo khắc phục | Chưa có | 317e04cc7cbb9abae9194161bc4655094516487beb671aaf75b786c4e1ed91f9 |
| docs/reviews/EXP-010-R3_TEST_EVIDENCE.md | Bằng chứng kiểm thử | Chưa có | 47668cef18f68c78f16bfeb2db5c98ec5d7bf2aa2d4c722db036f05451822919 |

CHANGELOG.md trước thay đổi có SHA-256 da5dc45c83597196c2b35bb16d892505660bea1be67e9f3d59bc23b07fa12421. Hash sau thay đổi có thể lấy từ Git blob của commit bàn giao.

## [EXP-010-R3-QA] 2026-12-16 — Xác minh độc lập Archive & HTTP

Theo R1-DO-042, xác minh QA-01/QA-02, sáu finding R1 và các trường hợp HTTP, snapshot, manifest, staging. Verdict `PASS_WITH_NON_BLOCKING_FINDINGS` với giới hạn race staging khi tiến trình khác có quyền ghi thư mục. Focused **50 passed, 1 skipped, 1 xfailed**; full regression **232 passed, 1 skipped, 1 xfailed**, exit 0. `--runxfail` tái hiện race staging, exit 1. Cleanup callback pytest báo WinError 5 sau kết quả, không đổi exit code. Không sửa implementation/protocol/P01, không acquisition/backtest/MT5 và không mở EXP-020.

SHA-256 tính trên Git blob với LF.

| File | Lý do | Trước | Sau |
|---|---|---|---|
| `tests/test_exp010_r2_final_qa.py` | Thêm HTTP truncation/chunked, snapshot lifecycle và staging race | `cd6c8ab29d568d6f51203503447e169f305a5bffe46796e7f2abbf7553bea5c4` | `43516c323da1721b47159b152fc5be7d2a59ae785a726ac813841bc9e1154cf5` |
| `docs/reviews/EXP-010-R3_QA_REPORT.md` | Ma trận, findings và verdict độc lập | Chưa có | `2324b117ae123bbc6a7bdeff01cf02ea190a9744a0aadbab145d97896c289823` |
| `docs/reviews/EXP-010-R3_QA_TEST_EVIDENCE.md` | Focused/full regression evidence | Chưa có | `18ba0f28073814f487300817a009e68adedd2da64ccccf3387219b6781278b33` |

SHA-256 của `CHANGELOG.md` trước thay đổi là `c921f5ecf646a6d69bf33ea17fea7b7f1d11144acc763b295b41705da99776bb`. Hash sau thay đổi có thể lấy từ Git blob của commit bàn giao.
## [EXP-BATCH-01-R1] 2026-12-17 — Cloud Resume Evidence

Theo R1-DO-047, ghi nhận kết quả environment setup, regression và HistData pilot tại Cloud. Không thay đổi code hoặc cấu hình research; chưa hoàn thiện các deferred engine/scalability findings. Pilot `2024-08` dừng sau 2 attempts với `unexpected HTTP content type`; không có raw data. Xem `docs/reviews/EXP-BATCH-01-R1_COMPLETION_REPORT.md`.

