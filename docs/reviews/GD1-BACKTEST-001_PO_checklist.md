# GD1-BACKTEST-001 — PO chạy A/B/C cố định 01–10/2026

1. Chọn Expert GD1_QUOTE/EMA920_Pro_v31_Bot_v1.1 bản đã compile ac86e68. Dùng OANDA_Global-Demo-1, XAUUSD.sml M5, AUTO Strategy Tester, Every tick based on real ticks, 2.500 USD, hedging, leverage 1:2000, No Delay, Optimization Off, Forward No. Ngày server From 2026.01.01, To 2026.11.01.
2. Nạp SET riêng theo lượt A 202612030110, B 202612030111, C 202612030112. Giữ CONFIG_ID preset hiện hành. Chạy lần lượt. Nếu Tester báo init fail, halt, lỗi lệnh/thiếu dữ liệu, dừng và gửi tab Nhật ký.
3. Lưu Settings/Inputs, Nhật ký và báo cáo Tester có Total Deals, Total Net Profit. Che thông tin tài khoản. Báo Lead khi chạy xong. Lead đọc DEALS, ORDERS, TICKGAP, META, POSITION, SUMMARY, LEG và SIGNAL trong Common/Files local.
4. Lead đối soát với đúng verifier ac86e68 và bộ chấm R3 đã cập nhật. Giữ cửa sổ VN 01/01 00:00 đến trước 01/11 00:00 theo nến tín hiệu. Xác nhận vốn đầu và trạng thái flat, kiểm H4 của C theo seed 600 nến, phân loại EA_STOP và khoảng trống tick. Các phút đầu không được Tester mô phỏng ghi rõ là ngoài phiên đủ điều kiện vào lệnh của A/B/C, không đổi biên tính điểm.

Ba lượt cố định không bao gồm walk-forward hoặc lưới độ bền. Chỉ chốt phần kết luận Cổng 1 khi có đủ tất cả tiêu chí theo GD1-DEC-001.

## Đối chiếu lượt đầu và chạy lại

Journal và META xác nhận các RUN_ID 202612030110, 202612030111, 202612030112 đều hoàn tất với cửa sổ server 2026.11.01 đến 2026.11.28. Số vị thế và ròng lần lượt 17 / 187,47 USD, 24 / 325,00 USD và 16 / 332,22 USD. Đây là lượt tháng 11. Lần bấm Start thứ hai của B bị từ chối vì RUN_ID trùng, giữ file của lần đầu. Không có dữ liệu đủ để chấm 01–10 từ ba lượt này.

Giữ nguyên build và file cũ. Dùng SET mới trong reports/build/GD1-BACKTEST-001-retry-ac86e68. Nạp SET A 202612030113, vào tab Settings/Tùy chỉnh, chọn khoảng ngày tùy chỉnh, đặt From 2026.01.01 và To 2026.11.01. File SET chỉ chứa Inputs, không đặt hai ô ngày. Kiểm ngày ngay trước Start. Chạy A trước rồi gửi trạng thái để Lead kiểm Journal theo RUN_ID. Chỉ sau khi xác nhận đúng ngày, dùng B 202612030114 và C 202612030115, kiểm lại ngày ở từng lượt.

## A 202612030113 — Ngày đúng, mở lượt B/C

Journal xác nhận cửa sổ server 2026.01.01 00:00 đến 2026.11.01 00:00, OANDA_Global-Demo-1, XAUUSD.sml M5, tick thật, vốn 2.500 USD và leverage 1:2000. META xác nhận trạng thái flat khi bắt đầu, warmup READY và không lỗi lệnh, deal/ghi file, halt hoặc loại do lot. SUMMARY run_complete=1 và kết thúc flat. Không có lệnh trước cửa sổ, không có EA_STOP. Lần Start lặp cùng 113 bị từ chối, không ghi đè.

948/948 deal đối soát đúng ticket deal/lệnh, hướng, giá và lot với Journal. Vốn cuối 2.240,80 USD. 237 vị thế, 119 thắng, 118 thua. PnL gross deal −259,95 USD, swap +0,75 USD, commission/fee 0, ròng −259,20 USD, PF 0,8803103 và E −0,0402855R. Đã đạt số vị thế tối thiểu; số quan sát chưa đạt ngưỡng ròng/PF/expectancy. Verdict cấu trúc NEEDS_CROSS_CHECK. 223 khoảng giữa tick quan sát, trong đó 9 mốc có leg mở (16 chân, 7 vị thế, không có deal nằm trong gap). Sáu mốc khớp dạng rollover/cuối tuần. Ba gap trong phiên cần xác minh gồm 13/02 12:36:45–12:38:07, 06/04 19:55:36–19:56:40 và 07/04 02:11:01–02:12:29 giờ server. Chưa kết luận ảnh hưởng.

PO có thể dùng B 202612030114 và C 202612030115 với ngày server giống A; rà gap của A không yêu cầu chạy lại A. Dữ liệu per-deal/audit lưu local trong reports/GD1-BACKTEST-001/A_202612030113. Cổng 1 chưa chấm đủ.
