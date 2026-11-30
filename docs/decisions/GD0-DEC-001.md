# GD0-DEC-001 — Quyết định của PO về repository và broker

- **Ngày ghi nhận:** 2026-11-30
- **Liên quan:** GD0-INIT-001 (CONDITIONAL PASS), GD0-INIT-002
- **Người quyết định:** PO (người dùng dự án)
- **Ghi nhận bởi:** Implementation Agent, theo chỉ thị của Tech Lead

## Quyết định

| # | Hạng mục | Quyết định |
|---|---|---|
| 1 | Quyền riêng tư repository GitHub `quan0604/ai_trading_copilot` | **PUBLIC**. Giữ nguyên, không đổi sang PRIVATE. |
| 2 | Công khai mã nguồn chiến lược | **Cho phép.** Mã Pine, EA và các file phát triển trong `src/`, `tools/`, `tests/` được phép đưa lên repository công khai. |
| 3 | Công khai preset A/B | **Cho phép.** `configs/02_CONFIG_PRESETS.json` được phép công khai. |
| 4 | MT5 / broker | **PENDING.** PO chưa chọn broker và chưa chọn bản MT5 cho dự án. Agent không tự chọn. |

## Phạm vi và giới hạn của quyết định

- Quyết định 2 và 3 chỉ cho phép **mã nguồn chiến lược và preset**. Không cho phép công khai:
  - dữ liệu giao dịch thô (CSV, XLSX, HTM xuất từ TradingView hoặc MT5);
  - log, báo cáo đối chiếu có dữ liệu giao dịch thật;
  - thông tin tài khoản, số tài khoản, mật khẩu, credentials, token, chat ID, MetaQuotes ID;
  - file `.ex4` và `.ex5`;
  - cache và file tạm.
- Các mục này vẫn bị `.gitignore` loại trừ và không được commit.
- Quyết định không cho phép push tự động. Việc push phải được Tech Lead phát hành trong từng task.
- Quyết định không thay đổi việc chọn broker, không phê duyệt chạy giao dịch thật, và không phê duyệt bất kỳ thay đổi logic nào.

## Hệ quả cho các task

- GD0-INIT-002: được phép commit baseline lên local và push `main` lên `origin` khi mọi kiểm tra đạt PASS.
- Các nhánh `feature/gd0-*` chỉ tạo local. Không push nếu chưa có chỉ thị riêng.
- Task 0.5 (chạy đối chiếu) vẫn phụ thuộc quyết định broker của PO.
