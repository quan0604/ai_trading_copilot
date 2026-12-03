# GD1-BACKTEST-001 — Nghiệm thu kết quả cố định 01–10/2026

Ngày 03/12/2026. Ba lượt dùng EA ac86e68, Expert GD1_QUOTE, OANDA_Global-Demo-1, XAUUSD.sml M5, tick thật, vốn 2.500 USD, leverage 1:2000, ngày server 01/01/2026 đến 01/11/2026. Mốc chấm theo ngày VN và nến tín hiệu. SUMMARY hoàn tất và FLAT, không EA_STOP, không deal ngoài cohort. C có htf_warmup_target=600, htf_seed_start_server 2025.08.06 04:00, missing_entry/replay=0.

| Preset | RUN_ID | Deal khớp Journal | Vị thế | Vốn cuối USD | Ròng USD | PF | Expectancy R |
|---|---|---:|---:|---:|---:|---:|---:|
| A | 202612030113 | 948/948 | 237 | 2240,80 | −259,20 | 0,88031 | −0,040286 |
| B | 202612030114 | 1520/1520 | 380 | 2129,90 | −370,10 | 0,90726 | −0,037144 |
| C | 202612030115 | 840/840 | 210 | 2078,48 | −421,52 | 0,80850 | −0,101783 |

So từng deal theo ticket, order ticket, hướng, lot, giá khớp và đối chiếu net đến cent với vốn cuối trừ vốn đầu. PnL sau chi phí từ deal. Swap A +0,75 USD, B −0,11 USD, C +0,93 USD. Commission/fee bằng 0 trong Journal/audit. Giá khớp đã chứa spread, không trừ lại. Cả ba đạt 150 vị thế và dưới ngưỡng PF 1,3, E +0,15R, ròng > 0 theo dữ liệu đã đối soát.

Verifier ac86e68 trả NEEDS_CROSS_CHECK cho cả ba do POSITION_OPEN_ACROSS_GAP. Không có deal nằm trong gap. Đếm riêng 9/14/9 khoảng có chân mở (7/12/7 vị thế A/B/C). Chưa xác minh ảnh hưởng trong phiên. Kiểm độ nhạy khi loại toàn bộ vị thế có chân mở qua gap, kể cả gap dạng nghỉ phiên, chỉ để kiểm độ ổn định của kết luận:

| Preset | Vị thế còn lại | Ròng USD | PF | E R |
|---|---:|---:|---:|---:|
| A | 230 | −359,84 | 0,833 | −0,0696 |
| B | 368 | −474,46 | 0,879 | −0,0527 |
| C | 203 | −442,54 | 0,794 | −0,1121 |

Bảng độ nhạy không thay kết quả chính và không giả định tái chạy equity. Không xác nhận Gate 1 PASS. Đề xuất PO không chọn preset A/B/C và dừng các lượt walk-forward/lưới độ bền cho ba preset hiện tại. Phần walk-forward/lưới chưa chạy và chưa có kết luận. Quyết định cuối thuộc PO. Các tệp audit/scorer per-run ở reports/GD1-BACKTEST-001, giữ ngoài Git.
