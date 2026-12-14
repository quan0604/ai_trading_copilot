# AI Trading Copilot

## Chương trình R1 • XAUUSD trên MT5 Demo

**14/12/2026 · Hồ sơ đề xuất chờ Tech Lead review.** EMA 9/20 đã đóng. Luồng A hỗ trợ quản lý rủi ro và nhật ký giao dịch tay, chờ PO xác minh runtime. Luồng B kiểm định độc lập H1 và H2 đã khóa. Dữ liệu DATA_PARTIAL, pipeline cần sửa F08–F16 rồi QA độc lập. DEV Engine, backtest DEV, HOLDOUT và production chưa được cấp phép.

| Cần tìm | Tài liệu |
|---|---|
| Bắt đầu và bước tiếp theo | [Master Plan](docs/research/R1_MASTER_IMPLEMENTATION_PLAN.md) · [Roadmap](docs/research/R1_ROADMAP.md) |
| Giao việc và nghiệm thu | [Task catalog](docs/research/R1_TASK_BREAKDOWN.md) · [Kiến trúc](docs/research/R1_SYSTEM_ARCHITECTURE.md) · [Rủi ro](docs/research/R1_RISK_REGISTER.md) |
| Nguồn có thẩm quyền | [Chương trình](docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md) · [Đặc tả](docs/research/R1_PREREGISTRATION.md) · [Quyết định](docs/DECISIONS.md) |
| Dữ liệu | [Manifest](docs/research/R1_DATA_MANIFEST.md) · [Lịch](docs/research/R1_CALENDAR_MANIFEST.md) · [Phí](docs/research/R1_COST_MODEL_MANIFEST.md) · [Symbol](docs/research/R1_SYMBOL_SPECIFICATION.md) |
| Hồ sơ lịch sử | [Cổng 1](docs/gates/GD1_GATE_1.md) · [Bài học GĐ1](docs/gates/GD1_POSTMORTEM.md) |

---

## Lưu trữ GĐ0/GĐ1

Phần bên dưới mô tả mục tiêu và trạng thái tại thời điểm lập hồ sơ EMA.

Dự án nghiên cứu kỹ thuật: biến chiến lược **EMA 9/20 Cross Pro v3.1** (Pine Script v6, TradingView) thành bot tín hiệu chạy native trên MetaTrader 5, cho cặp **XAUUSD khung M5**.

> Nghiên cứu kỹ thuật — không phải lời khuyên đầu tư. Chưa đặt lệnh trên tài khoản thật.

## Mục tiêu lịch sử: Giai đoạn 0 — Strategy Parity

**EA trên MT5 phải tái tạo đúng tín hiệu của Pine trên TradingView cho cả preset A và B.**

Cổng 0 (theo `docs/requirements/00_PROMPT_LEADER_GD0.md`, mục 2):

1. Trên 02–27/11/2026, ≥ 90% tín hiệu EA trùng TradingView về thời điểm nến tín hiệu và hướng, cho cả A và B.
2. Mọi tín hiệu lệch đều có nguyên nhân được phân loại.
3. SL / TP1 / TP2 của các lệnh khớp lệch không quá 0.5 × spread trung vị, hoặc có giải thích.
4. Xác nhận broker có dữ liệu tick thật đủ cho 01/01–27/11/2026.

## Nguyên tắc cốt lõi

- **Pine là nguồn sự thật** về logic giao dịch. EA sửa theo Pine, không ngược lại.
- **Preset A/B được đóng băng** (`configs/02_CONFIG_PRESETS.json`). Không chỉnh tham số, không thêm bộ lọc trong baseline.
- **Không sửa baseline.** Không tối ưu tham số. Không chạy giao dịch thật.
- Ý tưởng cải tiến ghi vào backlog, không làm.
- Mọi thay đổi có changelog (`CHANGELOG.md`) và bằng chứng kiểm thử.
- Mọi con số trong báo cáo tính từ file PO gửi, không ước lượng.

Chi tiết quy tắc làm việc: xem [AGENTS.md](AGENTS.md). Quyết định của PO: [docs/decisions/GD0-DEC-001.md](docs/decisions/GD0-DEC-001.md).

## Cấu trúc thư mục

| Thư mục / file | Nội dung |
|---|---|
| `docs/requirements/` | Tài liệu nguồn của Leader (prompt GĐ0, bối cảnh dự án) |
| `docs/decisions/` | Quyết định của PO và Tech Lead (ví dụ `GD0-DEC-001.md`) |
| `docs/tasks/` | Thẻ công việc (task card) |
| `docs/reviews/` | Báo cáo bàn giao và đánh giá |
| `docs/gates/` | Biên bản gate review (theo mẫu mục 8 của prompt Leader) |
| `baseline/pine/` | Bản Pine v3.1 nguyên gốc — **đóng băng, không sửa** |
| `baseline/mql5/` | Bản EA v1.0 nguyên gốc — **đóng băng, không sửa** |
| `baseline/SHA256SUMS.txt` | SHA-256 của baseline và preset |
| `configs/` | Preset JSON nguyên gốc — **đóng băng, không sửa** |
| `src/pine/`, `src/mql5/` | Mã làm việc (Pine v3.1.1, EA v1.1) — tạo ở các task 0.1 và 0.2 |
| `tools/` | Script hỗ trợ (sẽ có `parity.py` ở task 0.4) |
| `tests/` | Test tự động; fixture ẩn danh trong `tests/fixtures/` |
| `data/tradingview/`, `data/mt5/` | Dữ liệu xuất thô (log, list of trades). **Không commit** — xem `.gitignore` |
| `reports/` | Báo cáo đối chiếu sinh ra. **Không commit**, trừ bản tổng hợp trong `reports/summary/` đã loại thông tin riêng tư |
| `CHANGELOG.md` | Nhật ký thay đổi |

## Baseline và preset

| File | Vị trí | Ghi chú |
|---|---|---|
| Pine v3.1 | `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | Nguyên bản, khớp byte với gói Leader |
| EA v1.0 | `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | Nguyên bản, chưa từng compile trong môi trường có MetaEditor do Leader cung cấp |
| Preset | `configs/02_CONFIG_PRESETS.json` | Preset A (`V31-A-20261127`) và B (`V31-B-20261130`) |

Kiểm tra toàn vẹn (PowerShell, từ thư mục gốc dự án):

```powershell
Get-FileHash -Algorithm SHA256 baseline\pine\03_EMA_9_20_Cross_Pro_v3.1.pine, baseline\mql5\04_EMA920_Pro_v31_Bot_v1.0.mq5, configs\02_CONFIG_PRESETS.json
```

So sánh với `baseline/SHA256SUMS.txt`. Hai file này không được thay đổi; mọi thay đổi logic đi vào `src/`, có changelog.

## Lưu ý về mặc định trong code

Mặc định của Pine v3.1 **không** khớp preset (ví dụ: `riskPct` 0.5 so với 0.75 của A; `needBeyond` mặc định bật, A tắt; `useWhip`, `useSep`, `useSess` mặc định tắt, A bật). Preset là nguồn đúng: phải áp đủ toàn bộ input theo JSON khi đối chiếu. Mặc định của EA v1.0 khớp preset A.

## Gói tài liệu nguồn

Nguồn: `Leader_GD0_package.zip` (SHA-256 `A6B639BBB1ABAE6BD39A46D4DA6282E952D0D4235F27FDEB3107331F76EA0E70`). Gói có 5 file, không có gói GD0-R1 nào để lưu làm ứng viên tham khảo.

## Vai trò

| Vai | Phụ trách trong GĐ0 |
|---|---|
| Leader / Tech Lead | Điều phối, review, báo cáo cổng |
| Quant | Task 0.1 — preset trong Pine |
| MQL5 Engineer | Task 0.2, 0.5 — EA v1.1 |
| Data Engineer | Task 0.4, 0.5 — `parity.py` và báo cáo |
| PO | Task 0.3 — xuất dữ liệu TradingView; compile và chạy MT5 trên máy; duyệt cổng; chọn broker |

## Trạng thái

- GĐ0 đang ở task **GD0-INIT-002** (xác minh và đóng băng baseline). Tiền nhiệm: GD0-INIT-001 (CONDITIONAL PASS).
- Repository GitHub là **PUBLIC**, theo quyết định PO trong `docs/decisions/GD0-DEC-001.md`.
- **MT5 / broker: PENDING.** Chưa chọn broker. Đây là blocker cho việc chạy đối chiếu ở task 0.5, chưa chặn các task 0.1, 0.2 và 0.4 ở mức code.
- Nhánh phát triển local (từ cùng baseline): `feature/gd0-quant-preset`, `feature/gd0-mql5-parity`, `feature/gd0-data-parity`.
