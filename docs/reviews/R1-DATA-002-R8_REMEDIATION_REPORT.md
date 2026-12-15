# R1-DATA-002-R8 — Authority Contract & QA Closure

**Status** `READY FOR REVIEW` · **Ủy quyền** R1-DO-017 · P01 / P0  
**Ngày** 15/12/2026, Asia/Ho_Chi_Minh

## Bàn giao

| Mục | Giá trị |
|---|---|
| Workspace | `r1-prereg-lock` |
| Environment | Windows, Python 3.13, pytest, fixture tổng hợp; không kết nối MT5 |
| Git remote | https://github.com/quan0604/ai_trading_copilot.git |
| Branch | `research/r1-xauusd-quant-to-bot` |
| Base HEAD | `47a0e5664a03ec56891b27d21b62d9e51960cda8` |
| Implementation SHA | `98e654343817229243c14c7834aacf968fc177be` |
| Remote SHA | Implementation đã push và `ls-remote` xác minh tại `98e654343817229243c14c7834aacf968fc177be`. SHA commit bàn giao được xác minh sau push cuối. |

File mới gồm kế hoạch `docs/superpowers/plans/2026-12-15-r1-data-002-r8.md` và báo cáo này. Các file sửa gồm hai công cụ Python, ba file test và `CHANGELOG.md`. SHA-256 trước/sau của mã và test nằm trong changelog.

## Finding resolution

| Finding | Xử lý | AC |
|---|---|---|
| R7-QA-F01 | Tính số bucket H1/H2 theo giờ đóng đã xác minh; khi đóng trước hoặc tại 20:00Z yêu cầu quote phút cuối trước đóng. | PASS |
| R7-QA-F02 | Evidence phí/spec phải khớp symbol, server, currency, nguồn, kỳ, khoảng hiệu lực; spec phải đủ mọi thông số. | PASS |
| R7-QA-F03 | Mọi partition phải có accounting, đối soát số dòng và lý do lọc trong danh sách cho phép, số nguyên không âm. | PASS |
| R7-QA-F04 | Root phải đúng ranh giới repository và SHA quyết định thuộc registry DO độc lập. Registry M1 thực vẫn rỗng. | PASS |
| R7-QA-F05 | Kiểm nguồn, symbol/server, kỳ 01–10/2026, tính lại số mẫu và median từ Bid/Ask có timestamp, chặn trùng quote ID. | PASS |
| R7-QA-F06 | Xác minh bốn authority và CSV lịch trước khi ghi/resume; CLI và API từ chối evidence sai. | PASS |

## Test evidence

- `python -u -B -m pytest -q -r xX -p no:cacheprovider --basetemp <temporary-directory> tests/`
- Kết quả toàn suite: Exit 0, `100 passed in 251.22s (0:04:11)`. Không còn xfail.
- Lượt regression đầu có 2 lỗi fixture cũ, đã sửa và chạy lại riêng hai ca với kết quả 2 passed.
- Các ca R7 không còn xfail; test tập trung ghi nhận 13 passed. Fixture dương có evidence đầy đủ và accounting. Ca âm thay đổi riêng evidence, lý do lọc, root, spread hoặc session. Các ca I/O phân vùng cũ gọi helper nội bộ để kiểm I/O riêng, còn các ca mới kiểm trực tiếp cổng authority.
- Các test M1 dương dùng registry giả qua monkeypatch trong test. Không thêm hash phê duyệt thật vào source.

## SHA-256 baseline và phạm vi

- `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` — `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` (working tree)
- `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` — `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` (working tree)
- `configs/02_CONFIG_PRESETS.json` — `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` (working tree)
- `docs/research/R1_PREREGISTRATION.md` — `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687` (working tree)

Không thay đổi baseline, preset, preregistration hoặc research gates. Không chạy acquisition, DEV/HOLDOUT hay giao dịch thật.

## Rủi ro và blocker

- Nguồn quote, phí, spec và lịch thật vẫn cần PO cung cấp và xác minh độc lập. Hash chứng minh tính toàn vẹn của artifact được cung cấp, chưa chứng minh nguồn bên ngoài là xác thực.
- Registry M1 và broker probe vẫn rỗng. Không cấp quyền M1. Data readiness giữ `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY`.
- Chưa có QA độc lập sau sửa. Đề nghị QA kiểm tra lại sáu finding và các fixture trước quyết định của TL/DO.

Dừng tại `READY_FOR_REVIEW`.
