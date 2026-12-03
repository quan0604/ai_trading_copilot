# Báo cáo Cổng 1 — A/B/C, kỳ cố định 01–10/2026

**Quyết định PO ngày 03/12/2026 — DỪNG, đóng GĐ1, không chọn preset A/B/C và không mở GĐ2.** Cả ba đủ số vị thế nhưng thấp hơn ba ngưỡng bắt buộc của kỳ cố định. [Quyết định và ngưỡng Cổng 1](../DECISIONS.md#gd1-dec-001--po-duyệt-mở-gđ1-cho-abc)

## Kết quả đã đối soát

| Preset và RUN_ID | Vị thế ≥ 150 | Ròng sau chi phí > 0 | PF ≥ 1,3 | Expectancy > +0,15R |
|---|---:|---:|---:|---:|
| A / 202612030113 | 237 — đạt | −259,20 USD | 0,880 | −0,040R |
| B / 202612030114 | 380 — đạt | −370,10 USD | 0,907 | −0,037R |
| C / 202612030115 | 210 — đạt | −421,52 USD | 0,809 | −0,102R |

Các cột ròng, PF và expectancy đều dưới ngưỡng. **Walk-forward, xếp hạng theo expectancy walk-forward và lưới độ bền chưa thực hiện.** Tiêu chí lân cận có lãi chưa đánh giá. [Hồ sơ backtest cố định](../reviews/GD1-BACKTEST-001_TechLead_review.md)

## Phạm vi và nguồn bằng chứng

- EA `ac86e68`, binary đã khóa, MT5 Strategy Tester AUTO, tick thật, OANDA_Global-Demo-1, XAUUSD.sml M5, vốn ban đầu 2.500 USD. Ngày Tester theo server 01/01/2026 đến 01/11/2026. Cửa sổ tính điểm VN từ 01/01 00:00 đến trước 01/11 00:00 theo nến tín hiệu. Phần đầu ngày 00:00–05:00 VN không được mô phỏng nằm ngoài phiên vào lệnh, vốn mở kỳ 2.500 USD và trạng thái flat đã đối chiếu. [Checklist và xác nhận ngày](../reviews/GD1-BACKTEST-001_PO_checklist.md)
- Tech Lead đối chiếu **3.308/3.308 deal** với Nhật ký theo deal/order ticket, hướng, lot và giá. Tổng sau chi phí khớp số dư cuối trừ vốn đến cent. Cả ba có SUMMARY hoàn tất, cuối lượt flat, không EA_STOP. Giá khớp đã phản ánh spread. [Hồ sơ đối soát deal](../reviews/GD1-BACKTEST-001_TechLead_review.md)
- C đạt kiểm tra warmup H4 theo hợp đồng của build đã khóa. Mốc seed **06/08/2025 04:00 server** được ghi sau khi EA kiểm đúng 600 nến H4. META xác nhận target 600, thiếu H4 khi replay và xét lệnh bằng 0. Không có điều kiện bổ sung về số ngày lịch giữa seed và đầu kỳ. [Review biên chạy và warmup](../reviews/GD1-BACKTEST-PREP_TechLead_review.md)
- Đo spread tháng 11 đã hoàn tất với cận có điều kiện và số mẫu xác định riêng. Các cận không được trừ thêm vào PnL. [Hồ sơ đo spread](../reviews/GD1-QUOTE-004_TechLead_review.md)

## Giới hạn tick và độ nhạy

Verifier giữ `NEEDS_CROSS_CHECK` cho cả ba. Có **17 khoảng duy nhất** với chân lệnh mở. 11 khớp mẫu rollover hằng ngày, 2 khớp mẫu nghỉ cuối tuần, 1 bắt đầu lúc 19:58:59 server ngày 19/06, phù hợp với lịch đóng sớm Juneteenth của nhóm kim loại trước cuối tuần. Đây là đối chiếu theo lịch công bố và thời gian quan sát. [Giờ giao dịch XAU/USD của OANDA Global Markets](https://www.oanda.com/bvi-en/cfds/hours-of-operation/) · [Lịch nghỉ OANDA Global Markets](https://www.oanda.com/bvi-en/cfds/holiday-trading-hours/)

Ba khoảng ngắn trong phiên còn mở về ảnh hưởng, bắt đầu **13/02 12:36:45**, **06/04 19:55:36** và **07/04 02:11:01** giờ server, kéo dài khoảng 64–88 giây. Không có deal nằm trong các khoảng được gắn cờ. Bằng chứng hiện có chưa xác nhận ảnh hưởng tới lệnh. [Đối soát và phân loại](../reviews/GD1-BACKTEST-001_TechLead_review.md)

| Preset | Vị thế loại để kiểm độ nhạy | Còn lại | Ròng USD | PF | Expectancy R |
|---|---:|---:|---:|---:|---:|
| A | 7 | 230 | −359,84 | 0,833 | −0,0696 |
| B | 12 | 368 | −474,46 | 0,879 | −0,0527 |
| C | 7 | 203 | −442,54 | 0,794 | −0,1121 |

Phép kiểm loại toàn bộ vị thế có chân mở qua gap, kể cả khoảng nghỉ. Đây là độ nhạy trên tập vị thế đã khớp và giữ nguyên kết quả chính. Không suy ra cận trên cho kết quả giả định khi có đủ tick từ mức R tốt nhất đã quan sát.

## Quyết định đóng cổng

**PO duyệt DỪNG và không chọn preset A/B/C.** Không có preset đủ điều kiện bắt buộc của kỳ cố định để đưa vào xếp hạng. Cờ chất lượng dữ liệu được giữ trong hồ sơ. [GD1-DEC-003](../DECISIONS.md#gd1-dec-003--po-quyết-định-dừng-và-đóng-gđ1)

[Báo cáo rút kinh nghiệm GĐ1](GD1_POSTMORTEM.md) hoàn tất hồ sơ đóng kỳ từ dữ liệu đã có.
