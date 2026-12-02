## [GD0-R8-F1] 2026-12-02 — Gỡ định danh thư mục cài đặt MT5

- `docs/reviews/GD0-MQL5-004_handover.md`: thay 6 lần xuất hiện của 3 định danh thư mục cài đặt bằng placeholder. Giữ hướng dẫn File > Open Data Folder.
- Lý do gỡ: bảo vệ định danh thư mục cài đặt trên máy PO trong repository PUBLIC theo AGENTS.md mục 5 và GD0-DEC-001.
- SHA-256 tài liệu trước `2b9061b9f9c6fd09acf59fd6f8328954517840315e68963763378c54d3a03cd5`, sau `fa7a72eb523c8891d122fb5f7b1913eb3dd98963b9b3f15c57f57b5cbd931615`. Ref gốc `41c40a9787f0d5e35508fefeddba912e09813587`.
- QA nội dung bản thay thế tại `941d1541d4336d8ae401d28c8c7f4dcc9fc8a9a4`. SHA-256 CHANGELOG trước cập nhật `b5973c7a83bcea274a3239dc0bf86935f7ac3a596bc4184cfc0832b73ce98f4f`.

## [GD0-MQL5-004] 2026-12-01 — MT5 Runtime Preparation

### Thêm
- configs/mt5/V31-A-20261127_GD0-MQL5-004_prepared.set, configs/mt5/V31-B-20261130_GD0-MQL5-004_prepared.set — bản sao SET A/B với bốn InpTV* theo META PO cung cấp; giữ PAPER, M5 warmup và sentinel timezone.
- docs/reviews/GD0-MQL5-004_handover.md — khảo sát MT5/MetaEditor, candidate broker, compile và tester checklist; compile, demo login, tick history server và Strategy Tester vẫn UNVERIFIED.

### SHA-256 đầu ra mới
| File | Trước | Sau |
|---|---|---|
| configs/mt5/V31-A-20261127_GD0-MQL5-004_prepared.set | — | 7578e2bd5d91aa021f958cbbee8072148e73c91d0b5911e1f972fac3eb5d101ad |
| configs/mt5/V31-B-20261130_GD0-MQL5-004_prepared.set | — | 30692071f2092d8f79e94d40e67f9ee911203662a48884cd6f19179c05c15ac8 |
| docs/reviews/GD0-MQL5-004_handover.md | — | 2b9061b9f9c6fd09acf59fd6f8328954517840315e68963763378c54d3a03cd5 |

EA, Feed Inspector, Pine, baseline và preset JSON không đổi. Hash sau của CHANGELOG.md được báo trong handover cuối.
# CHANGELOG — AI Trading Copilot

Định dạng: mỗi mục ghi ngày, task ID, file đổi, lý do và hash trước/sau (nếu là file đóng băng hoặc baseline).

## [GD0-MQL5-003] 2026-11-30 — Final Preflight R3

### Đổi
- `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` — `P2S()` giữ số chữ số cần cho MT5 và tick TradingView; META ghi cross state sau replay; múi giờ chưa xác nhận dùng sentinel và từ chối chạy. Không đổi phép làm tròn chiến lược hoặc `MinIdx`.
- `docs/contracts/mt5_audit_v11.md` — làm rõ độ chính xác hiển thị, warmup/state đầu kỳ và trạng thái parity chưa xác minh; CSV header giữ nguyên.

### Thêm
- `configs/mt5/GD0-MQL5-003_V31-A_template.set`, `configs/mt5/GD0-MQL5-003_V31-B_template.set` — template PAPER/Tester/M5; TV spec và timezone chưa biết dùng sentinel để PO cung cấp.
- `src/mql5/scripts/GD0_Feed_Inspector.mq5` — đọc symbol spec, M5 OHLC và tick history trong phạm vi 2026-01-01 đến hết 2026-11-27; chỉ đọc local cache khi MT5 offline.
- `docs/reviews/GD0-MQL5-003_handover.md` — bàn giao R3, compile và parity còn chờ xác minh.

### SHA-256 trước/sau

| File | Trước | Sau |
|---|---|---|
| `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` | `56e0fe7ce7e74f8769c8fbdece6873ea61883cc5a13fd842d06fcd51be03a780` | `752a1eeacef885da3ca8ca8a40dffbd1ce8edf8a83758cd6176657b52416ba87` |
| `docs/contracts/mt5_audit_v11.md` | `efcc9342df317c41a705251c3a6589342844df4b2fd18330d81384ea0db86f8e` | `f539f039642fdd327ea74a7a3a2d3ce4a7f99266bb44939f3c7e158015c9d158` |
| `configs/mt5/GD0-MQL5-003_V31-A_template.set` | — | `43bdd90bc2013432f8e9a3eaca6304c86e1fad1ea6406c6821416f626175bf16` |
| `configs/mt5/GD0-MQL5-003_V31-B_template.set` | — | `bedfadfdd67c9143334446855d9f63199b67aea6e9822be7dfdd4ea8089a5e98` |
| `src/mql5/scripts/GD0_Feed_Inspector.mq5` | — | `0d07e6357a9f6f0fa3c68711ede3922d1543a27295db7c7fc2b23f2a13b80d34` |
| `docs/reviews/GD0-MQL5-003_handover.md` | — | `862e9130868fb96356c25114fc16001b1b7d70432855b42fc9aabd921523b2e6` |
| `CHANGELOG.md` | `37463b4cd402ad53a68d7ac34fc1d71790afe694df3a8cfb8dee2fd46215f066` | reported in final reply (self-hash not embedded) |

Baseline Pine, baseline MQL5 và `configs/02_CONFIG_PRESETS.json` không đổi; các hash xác nhận nằm trong handover R3.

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
