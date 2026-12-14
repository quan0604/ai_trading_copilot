# R1_ROADMAP — Lộ trình chương trình nghiên cứu R1 (XAUUSD.sml Quant-to-Bot)

- **Nhánh nghiên cứu chính thức:** `research/r1-xauusd-quant-to-bot`
- **Base checkpoint SHA:** `d0c3cc656faedea86fc273b7fbf2fbabe3e74936` (kế thừa `b860898` & `08ca64d`)
- **Chỉ thị tại mốc migration:** `R1-DO-006` (ngày 2026-12-14)
- **Data Readiness hiện tại:** `DATA_PARTIAL`
- **Luồng A (độc lập):** Giữ candidate `611cc0e078fcfbd2d6f91ae3af130eddfeed233d`, chờ PO compile và runtime verification (`A-GATE-001`).

> **Nguyên tắc quản trị:** Tài liệu này chỉ là bản đồ lộ trình. Roadmap **không** phải là ủy quyền (authorization) để tự kích hoạt bất kỳ nhiệm vụ downstream nào. Mỗi giai đoạn chỉ mở khi có quyết định bằng văn bản của Tech Lead / Decision Owner.

---

## Checkpoint 14/12/2026 · 5f86574

Theo DO-007 do PO cung cấp sau DO-006, **R1-DATA-002-R1 → QA độc lập → TL nghiệm thu → mới xét full acquisition**. DATA_PARTIAL, không mở DEV. Bảng dưới lưu mốc DO-006. Khi đọc trạng thái GĐ3–8, áp dụng cập nhật này và đối chiếu đặc tả khóa.

[Master Plan chờ review](R1_MASTER_IMPLEMENTATION_PLAN.md) · [Task và 40 test ID](R1_TASK_BREAKDOWN.md) · [Kiến trúc](R1_SYSTEM_ARCHITECTURE.md) · [Rủi ro](R1_RISK_REGISTER.md)

| Roadmap | Pha chi tiết đề xuất | Điểm kiểm soát |
|---|---|---|
| 1–2 | P00 | Giữ lock và inventory, xác minh continuity |
| 3 | P01–02 | Sửa F08–F16 trước acquisition |
| 4 | P03 | QA dữ liệu và quyết định TL riêng |
| 5 | P04–06 | Tách nền tảng, execution, strategy |
| 6 | P07 | T01–T39 và T12B, bao gồm F01–F03 |
| 7–8 | P08–09 | Baseline rồi robustness, DEV PASS cần đủ sáu điều kiện |
| 9 | P10–11 | EA riêng cho nhánh đạt DEV, sau đó parity |
| 10 | P12 | Preflight và một lượt HOLDOUT |
| 11 | P13 | Demo tách riêng, đối soát sự cố |
| 12 | P14 | Trình PO hoặc đóng nghiên cứu nếu cả hai trượt |

Thiếu dữ liệu là blocker. A độc lập. Tài liệu planning không cấp quyền thực thi.

## Bảng tổng hợp 12 giai đoạn R1 tại DO-006

| # | Giai đoạn | Phụ thuộc (Dependency) | Tiêu chí nghiệm thu (Acceptance Criteria) | Bằng chứng cần thiết (Evidence) | Trạng thái |
|---|---|---|---|---|---|
| 1 | **Specification lock** | Nguồn chương trình `R1_SOURCE_PROGRAM_2026-12-03.md`, quyết định 18 điểm mở (`R1-AMB-001..018`), erratum F01–F03 | Đặc tả H1/H2, lưới 18 ô, 5 láng giềng trực giao, tiêu chí cổng và synthetic cases được khóa không mơ hồ | `R1_PREREGISTRATION.md`, `R1_PREREG_DECISIONS.md`, `R1-PREREG-LOCK-001_INDEPENDENT_REVIEW.md`, commits `b860898`, `08ca64d` | **Hoàn thành** |
| 2 | **Historical data inventory** | Giai đoạn 1 (`08ca64d`) | Kiểm kê đủ nguồn dữ liệu hiện có (2026 spec/spreaddiag/deals), xác định khoảng trống 2024-H2/2025 và lịch tin USD 2025 | `R1_DATA_MANIFEST.md`, `R1_COST_MODEL_MANIFEST.md`, `R1_CALENDAR_MANIFEST.md`, `R1_SYMBOL_SPECIFICATION.md`, `R1-DATA-001_DATA_QUALITY_REPORT.md`, commit `d0c3cc65` | **Hoàn thành** |
| 3 | **Data acquisition** | Giai đoạn 2 (`d0c3cc65`), `R1-DO-006` | Kết nối MT5 Demo (`OANDA_Global-Demo-1`, `XAUUSD.sml`), xuất dữ liệu `[2024-07-01Z, 2026-01-01Z)` và lịch tin USD 2025, chạy kiểm định & tests | `tools/r1_mt5_data_export.py`, `tools/mql5/R1_ExportEconomicCalendar.mq5`, automated tests, dataset manifest + SHA-256, `R1-DATA-002_DATA_ACQUISITION_REPORT.md` | **Đang triển khai** |
| 4 | **Data readiness gate** | Giai đoạn 3 | Tech Lead & DO nghiệm thu độc lập: verdict đạt `DATA_READY_REAL_TICKS` hoặc `DATA_READY_M1_FALLBACK`; timestamp/calendar/cost/symbol authority thông suốt | Gate review xác nhận `DATA_READY_*` và ủy quyền mở DEV Engine | **Chưa mở** |
| 5 | **DEV Engine implementation** | Giai đoạn 4 (`DATA_READY_*`) + ủy quyền chính thức | Backtester Python cài đặt đúng đặc tả H1/H2, cost model, timestamp UTC, event-state machine M1/tick | Source `src/` DEV engine, CLI tái lập, tài liệu kiến trúc | **Chưa mở** |
| 6 | **Synthetic tests và independent code review** | Giai đoạn 5 | 100% synthetic test cases (`R1-T01..R1-T38` + erratum F01–F03) PASS; reviewer độc lập không có finding Blocking | Báo cáo test suite, báo cáo independent code review | **Chưa mở** |
| 7 | **DEV H1/H2** | Giai đoạn 6 | Chạy đúng baseline H1-G08 & H2-G09 trên DEV 2025; đánh giá độc lập các cổng DEV (Expectancy, PF, DD, số lệnh, phân phối tháng) | Kết quả chạy DEV riêng cho H1 và H2, báo cáo cổng DEV | **Chưa mở** |
| 8 | **Robustness evaluation** | Giai đoạn 7 (giả thuyết đạt DEV) | Kiểm tra lưới 18 ô và 5 láng giềng trực giao (`E > 0`), stability theo cohort | Báo cáo robustness H1/H2 | **Chưa mở** |
| 9 | **EA implementation và Python–EA parity** | Giai đoạn 7–8 (giả thuyết đạt) | EA MQL5 khớp Python trên 3 tháng DEV (`01–03/2025 UTC`), `>= 95%` Recall/Precision và cặp ghép `<= 1 tick` & `<= 0.05R` | Source EA, log Tester MT5, báo cáo `parity.py` | **Chưa mở** |
| 10 | **HOLDOUT** | Giai đoạn 8–9 đạt | Chạy duy nhất 1 lần mỗi baseline trên `[2026-01-01Z, 2026-11-28Z)`; kiểm tra 6/11 tháng dương, bỏ tháng best | Log MT5 Tester HOLDOUT, báo cáo cổng HOLDOUT riêng cho H1/H2 | **Chưa mở** |
| 11 | **FORWARD** | Giai đoạn 10 đạt | Paper trading trên tài khoản Demo tối thiểu 8 tuần, không gộp H1/H2 | Nhật ký Demo 8 tuần, báo cáo đối chiếu | **Chưa mở** |
| 12 | **Production readiness decision** | Giai đoạn 11 đạt | PO & Decision Owner phê duyệt bằng văn bản | Quyết định cổng cuối cùng (`GO` / `STOP`) | **Chưa mở** |
