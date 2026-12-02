# CHANGELOG — AI Trading Copilot

Định dạng: mỗi mục ghi ngày, task ID, file đổi, lý do và hash trước/sau (nếu là file đóng băng hoặc baseline).

## [GD0-R7-PREFLIGHT-REVIEW] 2026-12-02 — Chuẩn bị tích hợp sau preflight

- Chuẩn bị tích hợp local R12 vào ứng viên R13. SHA-256 công cụ `801d1c5dffc4fc41a5f2e163eecd652a96ceffa735933cf5b289e15429441d16`, test `9b33032747370b2f684b2dbda39b2ee33c8e7c7ff300230341f470aa7699c3be`.
- 117/117 unit test SYNTHETIC trên cây làm việc tích hợp. Chờ file thực R12 và compile/Tester C.
- SHA-256 CHANGELOG trước cập nhật `a115f436572b9a3882e75dc790254833fa7339b8706cd78051d55d0e6a9f7d33`.

## [GD0-R11/R13-QA-FIX] 2026-12-02 — Sửa theo phát hiện QA

- SHA-256 CHANGELOG trước cập nhật `ddeb642b6d5cfa7a27d34a84718a0e72ae40db370e995262a81bdc1647875d04`.
- `tools/parity_ea.py` SHA-256 sau `058e1baf56d7c4ba0eca80623be5230fc0b8c3a315d6ebf40396cbf9ba37f83b`.
- `tools/parity_schema.py` SHA-256 sau `3b552d803c4e5a5aa7287ce0fb9d77b26ec1ec841b356b4776b9d61549becd34`.
- `tools/parity.py` SHA-256 sau `e16c7d4e4f72b1a38efd85b1a1a43e562c56ecbf0402108081dac891fd46f2e9`.
- `tests/test_parity_regression.py` SHA-256 sau `59a8936fb269a279619b05b8f9b10a7252577fff270be7d692b919eddfef43a4`.
- SHA trước sửa nằm trong báo cáo QA theo HEAD gốc và worktree đã kiểm.
- 86 test SYNTHETIC và replay A/B log thật sau sửa. Compile và runtime C chờ PO.

## [GD0-R13] 2026-12-02 — Nhận parity preset C và audit H4

- `tools/parity.py`. SHA-256 trước `7504e5239406b32df905c9bb4d42ab7948f40b7f10551e526f3fc556066aa4b1`, SHA-256 sau `b8f7799f03395f224afad60e8cff03760b95ad978887a17d384dcb19c83955cd`.
- `tools/parity_schema.py`. SHA-256 trước `d9b25be668a89f8eec01d3c53d0d14a4d201f45dc0de92ae7572d8013668090b`, SHA-256 sau `1550476ad6f7d0cbb4b3a30c60a659710df7462d8f72def6dfd9e27271992b91`.
- `tools/parity_ea.py`. SHA-256 trước `c0eaa2d588b26245bacb2bdeceadc29ad8e63fc3e0ba37d03b0d8facf379814e`, SHA-256 sau `eeb4e132ceea076832ebe1545e509ce7e65e750e37ebf33efe39582a3036942b`.
- `tests/test_parity_regression.py`. SHA-256 trước `a34793138805d9bf619801e5070a902c0b80995e072c037ca9025fa139247e9c`, SHA-256 sau `88599e499390e063ed425bf4626af295007234d85a3f52e3b11a7a875af095f0`.
- Chạy 84 test với fixtures SYNTHETIC và replay hai bộ audit thật A/B. Báo cáo số liệu A/B nằm trong vùng reports bị Git loại trừ.
- SHA-256 CHANGELOG trước cập nhật `da3ebbaf4f41df6e7ff4f34dddf2c7b4824a66f9a18eeecad8e787e7c9d0f4bf`.

## [GD0-DATA-005-R3] 2026-12-01 — Feed Inspector output safety

### Đổi
- `tools/feed_inspector.py` — tái sử dụng `tick_inventory.validate_output_paths()` để chặn `--out` đè `--m5-csv` hoặc reference input, phát hiện alias, từ chối output đã tồn tại trước khi đọc input, và tạo JSON bằng exclusive mode `x`.
- `tests/test_data005.py` — thêm bốn synthetic F04 regression cho m5/reference collisions, existing output, relative/absolute, hardlink/symlink và Windows case aliases; xác nhận exit code khác 0 và SHA-256 input không đổi.
- `docs/reviews/GD0-DATA-005-R3_handover.md` — handover ngắn, kèm kiểm chứng newline/patch postimage.
- Review ZIP R3 chuẩn hóa bốn synthetic CSV từ CRLF sang LF theo `.gitattributes` (`* text=auto eol=lf`). Nội dung bản ghi không đổi sau newline normalization; từng postimage trong diff khớp bytes của fixture ZIP; full diff reverse-apply check PASS.

### Không đổi
- Parity, spread verification, baseline Pine/EA, preset A/B và `baseline/SHA256SUMS.txt`; không dùng real data; không commit/push/merge.

### SHA-256 trước / sau

Hash trước lấy từ candidate R2; handover là file mới. `CHANGELOG.md` không tự ghi hash của chính nó.

| File | Trước R3 | Sau R3 |
|---|---|---|
| `tools/feed_inspector.py` | `3338afb27f9d0644abfb169f67a0f20b989bdef50c8a7ae6ec7c9edcaf28047a` | `e2c5b3b15526c031b1dc6afa7914c2e34fe7f24ad5e23cc75402d170590cf370` |
| `tests/test_data005.py` | `04cc0999aa220a8cb14e2510f721492a1ff6014b00b45611a213ce8515212917` | `692536562c36064971e5bf2f6d7a6385cfc523892a50e0877f2b06a250881005` |
| `docs/reviews/GD0-DATA-005-R3_handover.md` | N/A | `2262f0f357e08fdee6ca57461894d53f99599c01020938a0c1d8a68e5638dbc0` |

## [GD0-DATA-005-R2] 2026-12-01 — Final review defect remediation

### Đổi
- `tools/tick_inventory.py` — preflight collisions for raw tick, market-closure CSV, JSON/daily outputs; resolve relative/absolute/symlink/hardlink/Windows case aliases; refuse existing outputs and exclusive-create destinations. Separate full-period and audit-window spread quality from positive-only evidence-eligible quantiles, with bounded per-population reservoirs and method/rank-error metadata.
- `tools/feed_inspector.py` — match approved MQL5 Feed Inspector schema (`BAR`, dot-date UTC `Z`); preserve exact UTC close join, report `DST_AMBIGUOUS`, `QUERY_ERROR`, `RUN_STATUS`, and unknown types explicitly.
- `tests/test_data005.py`, `tests/fixtures/synthetic/make_fixtures.py`, `tests/fixtures/synthetic/feed_inspector_m5_SYNTHETIC.csv`, `tests/fixtures/synthetic/README.md` — six new synthetic regressions for F01/F02/F03; fixture now follows the real 13-column Feed Inspector contract. The four GD0-DATA-005 CSV fixtures use consistent CRLF, including the quoted multiline TradingView field.
- `docs/guides/GD0-DATA-005_cli_guide.md`, `docs/reviews/GD0-DATA-005_regression_report.md`, `docs/reviews/GD0-DATA-005_handover.md` — update CLI/output protection, statistics scope, schema contract, regression evidence and review handover.

### Không đổi
- Pine/EA/preset baselines and `baseline/SHA256SUMS.txt` remain unchanged; the approved MQL5 source was read-only at `41c40a9787f0d5e35508fefeddba912e09813587`.
- No real tick data was read or uploaded; no commit, push, merge, baseline edit, or Gate 0 PASS claim.

### SHA-256 trước / sau

Hash trước là trạng thái candidate R1 ngay trước R2; hash sau là source R2 hiện tại. `CHANGELOG.md` không tự ghi hash của chính nó.

| File | Trước R2 | Sau R2 |
|---|---|---|
| `tools/tick_inventory.py` | `8ac9af252715062567478aa75e6a0a00c95933e625ff41e7d0704887e3edd76d` | `6ed12c86c6f353fc3c5baf4c42aaa02bbd2e6ce43c15e0a40e91d759374abe3f` |
| `tools/feed_inspector.py` | `ce4e25469c4569e3ae937dcef35641f87d90663a75c7d5fcecc7d6b4cdee3e3e` | `3338afb27f9d0644abfb169f67a0f20b989bdef50c8a7ae6ec7c9edcaf28047a` |
| `tests/test_data005.py` | `4a2eb6f7e1967d76c0097ad0d10f28c2bd82e1b64c003656104ee0158cbc039a` | `04cc0999aa220a8cb14e2510f721492a1ff6014b00b45611a213ce8515212917` |
| `tests/fixtures/synthetic/make_fixtures.py` | `795f53e3f7e908a6dbe8820dae28194447b28d5ce9c79c3449da3cffe731a2a4` | `dacfc878fe97eb643e8f29c2636e410d617c5088d6da8ca31b34ee9aabd6d2fb` |
| `tests/fixtures/synthetic/feed_inspector_m5_SYNTHETIC.csv` | `156c969cfe55ec8ce55848829bdefe37cb10c8491674706f057956c8c807b3cd` | `0b8706e678e1f48447fe75bfd9fcf11dbf44393f2ddc28b4d2a42411b1d6a3dc` |
| `tests/fixtures/synthetic/pine_tv_csv_en_SYNTHETIC.csv` | `53b9b23400a7b996f94569d92dc3f98629c550bed42e7ba0fc75130013f3187f` | `4695e2b783bcd364e4937c75347d55efdb3a3ad193f459305b50ef181eefa2ec` |
| `tests/fixtures/synthetic/pine_tv_csv_vi_SYNTHETIC.csv` | `ff016fe10bc97498d14fcd5c9e5868bd80114d7e74f26c3029a83bce47046077` | `b0ea9933b117d3321e6d9986003c58a735762c330f168456a862d50915eef2fc` |
| `tests/fixtures/synthetic/README.md` | `9af4c3da9954d70e24d5baecab3c01ad4179f8fcd7270e7d5f82e42fc21672c0` | `df3f1ce0c9487839c8caea2e98c8804e04b84e5cff36249564692d8fd149fce3` |
| `docs/guides/GD0-DATA-005_cli_guide.md` | `8f081627ffc05abcca520db7682aedfebc1da07c18878aaec47682d1c896fa35` | `0fd9844fe9ad148f70336033d37d6a96ffc39c1cdb09e37c64f60b9c6eb4d03f` |
| `docs/reviews/GD0-DATA-005_handover.md` | `d1eaf8d65ca063e34d459be20fa9ed391f13cc7a94dc22baf15955501600cf81` | `3bae91634af49dd5451a1322e3951943284797debc2989e6a0907a83a61f2bf8` |
| `docs/reviews/GD0-DATA-005_regression_report.md` | `6f69ee40f1ba6679c303ecc6cdf96ee36aa87858c60286c684b669dea327d749` | `33875441be2703f7a82167784ee54da2e4f31780eb694d0b85832a2659f7fa78` |

## [GD0-DATA-005] 2026-12-01 — Parser compatibility, spread verification, tick inventory và gate reporting

### Thêm
- `tools/tick_inventory.py`, `tools/feed_inspector.py` — utility inventory CSV tick theo streaming/external sort/daily aggregation bounded va adapter Feed Inspector M5 join exact UTC close; raw tick chi mo read-only.
- `tests/test_data005.py` va fixture `pine_tv_csv_{vi,en}_SYNTHETIC.csv`, `feed_inspector_m5_SYNTHETIC.csv`, `tick_inventory_SYNTHETIC.csv` — 16 regression synthetic cho CSV, spread, sort-run stress, daily aggregation, M5 adapter va Gate summary.
- `docs/guides/GD0-DATA-005_cli_guide.md`, `docs/reviews/GD0-DATA-005_regression_report.md`, `docs/reviews/GD0-DATA-005_handover.md` — hướng dẫn và evidence/handover; không chứa raw PO data.

### Đổi
- `tools/parity_pine.py` — hỗ trợ TradingView Date/Day/Message CSV, UTF-8 BOM, quote/comma/newline; không dùng cột Date làm signal key; DIAG/unknown AUDIT2 kind không bị bỏ qua.
- `tools/parity_ea.py`, `tools/parity.py` — zero/missing/invalid spread không tạo PASS; EA BAR va quote CSV deu chi diagnostic/provisional; operator attestation khong xac thuc provenance/completeness; report tach structural validation, provenance va coverage, luon giu absolute price differences.
- `tools/parity_schema.py` — tăng version parity CLI lên `0.4.0-GD0-DATA-005`.
- `tests/fixtures/synthetic/README.md`, `tests/fixtures/synthetic/make_fixtures.py` — ghi nhận fixture CSV và cập nhật diễn giải tolerance diagnostic.
- `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.{md,csv}` — tạo lại synthetic report với spread provisional và Gate 0 NOT CLAIMED.
- `tools/tick_inventory.py` — exact duplicate external sort online fan-in 64; timestamp ordering/gaps O(1); day counts SQLite-backed (buffer 2,048 keys, 2 MiB cache, JSON cap 10,000 day keys, optional streamed CSV); Algorithm-R reservoir co rank-error estimate va memory metadata. Gap khong bi tu gan la mat du lieu/market closure.
- `tools/feed_inspector.py` — coverage differences va market session classification duoc ghi UNCLASSIFIED/NOT_EVALUATED neu chua co approved calendar; invalid OHLC duoc bao, khong ghep vao data bars.
- `docs/guides/GD0-DATA-005_cli_guide.md` — lenh PO dien duong dan cho Pine/EA A/B, Feed Inspector va raw tick; ghi ro schema, epoch/timezone va chay raw local, khong upload.
- `docs/reviews/GD0-DATA-005_handover.md`, `docs/reviews/GD0-DATA-005_regression_report.md` — ket qua final review fixes, 73 tests va real-data limitations.

### Không đổi
- Pine baseline, EA baseline, preset A/B và `baseline/SHA256SUMS.txt`; ba hash trong manifest vẫn khớp.
- Không commit/push/merge; không chạy real-data qualification vì chưa có raw tick path/timezone và Feed Inspector exports.

### SHA-256 trước / sau

Hash trước lấy từ approved base `d0b3019ce9e57817ee072aa5bf141637b1cd8e50`; file mới ghi `N/A` ở cột trước. Hash của `CHANGELOG.md` không lặp trong chính nó.

| File | Trước | Sau |
|---|---|---|
| `docs/guides/GD0-DATA-005_cli_guide.md` | N/A | `8f081627ffc05abcca520db7682aedfebc1da07c18878aaec47682d1c896fa35` |
| `docs/reviews/GD0-DATA-005_handover.md` | N/A | `d1eaf8d65ca063e34d459be20fa9ed391f13cc7a94dc22baf15955501600cf81` |
| `docs/reviews/GD0-DATA-005_regression_report.md` | N/A | `6f69ee40f1ba6679c303ecc6cdf96ee36aa87858c60286c684b669dea327d749` |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.csv` | `681cc705bca4ed092b1612fa1cf6f5f4b87da0ad17ab844c1ba034a048aae726` | `d46620fa146c145d4c127a2ba7224d836c4686e3e8508e5b045628d3ab4349ea` |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.md` | `60d8201d10e83aa44bbbc796463dceaa08863b93b4466ade63cc4c16aeddcde2` | `c99a6f277ae9ff14944f9b7d0233270d8401885d70491a15068851e787430b4e` |
| `tests/fixtures/synthetic/README.md` | `3f55b8afe0919133c95318fcc0bb4694f5506de0ee830b77026e035a93845045` | `9af4c3da9954d70e24d5baecab3c01ad4179f8fcd7270e7d5f82e42fc21672c0` |
| `tests/fixtures/synthetic/feed_inspector_m5_SYNTHETIC.csv` | N/A | `156c969cfe55ec8ce55848829bdefe37cb10c8491674706f057956c8c807b3cd` |
| `tests/fixtures/synthetic/make_fixtures.py` | `52865beac4d9e0990b631a663b727f88aa155d84b2e2867ae667be1df9b2b14e` | `795f53e3f7e908a6dbe8820dae28194447b28d5ce9c79c3449da3cffe731a2a4` |
| `tests/fixtures/synthetic/pine_tv_csv_en_SYNTHETIC.csv` | N/A | `53b9b23400a7b996f94569d92dc3f98629c550bed42e7ba0fc75130013f3187f` |
| `tests/fixtures/synthetic/pine_tv_csv_vi_SYNTHETIC.csv` | N/A | `ff016fe10bc97498d14fcd5c9e5868bd80114d7e74f26c3029a83bce47046077` |
| `tests/fixtures/synthetic/tick_inventory_SYNTHETIC.csv` | N/A | `0b408ffac4a531a9621def3ea73488b2a56cd34e08eb54aadc53c13b62141232` |
| `tests/test_data005.py` | N/A | `4a2eb6f7e1967d76c0097ad0d10f28c2bd82e1b64c003656104ee0158cbc039a` |
| `tools/feed_inspector.py` | N/A | `ce4e25469c4569e3ae937dcef35641f87d90663a75c7d5fcecc7d6b4cdee3e3e` |
| `tools/parity.py` | `b81d517770d67f8bf20cd31cb87729a5a976123182d23d0cafe548d11b2a5641` | `7504e5239406b32df905c9bb4d42ab7948f40b7f10551e526f3fc556066aa4b1` |
| `tools/parity_ea.py` | `bfb78b8a7a809dc780ef321d5331022ec9c3106babb04a7f0ef1f3a4e0692703` | `c0eaa2d588b26245bacb2bdeceadc29ad8e63fc3e0ba37d03b0d8facf379814e` |
| `tools/parity_pine.py` | `ce202cf8639eb7d8d950b5341305f26a4258c36a95a14ef1bb3cb3ad9068a8e3` | `b2aa2f8f392ccaa3cd66d301148bdd0f48d2859b143d3a0091b15b2b7beaf0ef` |
| `tools/parity_schema.py` | `15f88e084fe5b6695d922b0d69aded8b2ea5f3172290ca1ebe81cf9cbdef9d95` | `d9b25be668a89f8eec01d3c53d0d14a4d201f45dc0de92ae7572d8013668090b` |
| `tools/tick_inventory.py` | N/A | `8ac9af252715062567478aa75e6a0a00c95933e625ff41e7d0704887e3edd76d` |

## [GD0-DATA-002] 2026-11-30 — Contract Integration & Validation R2 (nhánh feature/gd0-data-parity, PR #3)

### Thêm
- `tools/parity_schema.py`, `tools/parity_pine.py`, `tools/parity_ea.py`, `tools/parity_match.py` — tách module theo schema Pine v3.1.1, EA 1.1, khớp trùng lặp, muc giá.
- `tests/parity_helpers.py`, `tests/test_parity_regression.py` (23 regression cho D01–D05).
- `tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt`, `pine_audit_v31_legacy_SYNTHETIC.log`, `ea_csv_SYNTHETIC/*.csv` (9 KIND).
- `.github/workflows/parity-tests.yml` — kiểm tra SHA-256 baseline và unit test; không secret, không upload.
- `docs/guides/GD0-DATA-002_parity_cli.md`, `docs/reviews/GD0-DATA-002_handover.md`.

### Đổi
- `tools/parity.py` — viết lại thành orchestrator mỏng, phiên bản `0.2.0-GD0`; in ket luan một lần.
- `tests/test_parity.py` — 18 test gốc cập nhật sang schema R2; kết quả 41/41 test pass (18 + 23).
- `tests/fixtures/synthetic/make_fixtures.py`, `evidence_SYNTHETIC.csv`, `README.md` — sinh lại kịch bản A, B, C, D, E, F, I.
- `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.{md,csv}` — tạo lại bằng công cụ mới; không có đường dẫn tuyệt đối.
- `.gitignore` — thu hẹp exception (D06): chỉ `tests/fixtures/synthetic/**` và `reports/summary/SYNTHETIC_*`; bỏ exception `.xlsx`. Ghi chú (comment) được viết lại không dấu.
- `.gitattributes` — thêm `tests/fixtures/synthetic/ea_csv_SYNTHETIC/*.csv -text` để giữ CRLF của fixture EA (ngoài danh sách D06; xem handover mục 6.3).
- `CHANGELOG.md` — mục này.

### Xóa
- `tests/fixtures/synthetic/pine_audit_SYNTHETIC.log`, `tests/fixtures/synthetic/tv_list_of_trades_SYNTHETIC.csv` — fixture v3.1 cũ, thay bằng fixture v3.1.1 và legacy.

### Không đổi
- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` — SHA-256 `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` (không đổi).
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` — SHA-256 `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` (không đổi).
- `configs/02_CONFIG_PRESETS.json` — SHA-256 `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` (không đổi).
- Pine, EA (MQL5), preset A/B: không sửa.

### Hash trước / sau (file đã sửa, git blob HEAD và bản làm việc)
| File | Trước (HEAD, 16 ký tự đầu SHA-256) | Sau (16 ký tự đầu SHA-256) |
|---|---|---|
| `tools/parity.py` | 07cf4c12cbc6efef | e72339364f29f5f0 |
| `tests/test_parity.py` | fd0a7100d4f93fdd | dbc77247298f698a |
| `tests/fixtures/synthetic/make_fixtures.py` | 33eba69cee12f338 | b951401c9519a1ea |
| `tests/fixtures/synthetic/evidence_SYNTHETIC.csv` | 336ecc1c0281f9a7 | 984be1c7ea118783 |
| `tests/fixtures/synthetic/README.md` | 12db0127edb9ada0 | 690f8380d363715a |
| `.gitignore` | c571af3691703bc0 | b92f4092848f28ba |
| `.gitattributes` | e9b30f6b4b4ec4ed | 85caf66285b7314c |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.md` | fe5b0133e2513d2d | 60d8201d10e83aa4 |
| `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.csv` | 2c0b7aa674d52dad | 034ea6c0ae996e8e |

Hash "sau" ở bảng trên được tính lại sau lần sửa cuối cùng, trước commit.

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
