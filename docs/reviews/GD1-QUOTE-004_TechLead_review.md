# GD1-QUOTE-004 — Đối soát A/C và chốt đo spread A/B/C

Ngày 03/12/2026. Dùng build ac86e68. Journal của A 202612030108 và C 202612030109 xác nhận Expert GD1_QUOTE, tick thật, vốn 2.500 USD, leverage 1:2000 và cùng cửa sổ server 01/11–28/11/2026 với B 202612030107. Toàn bộ 228 deal khớp theo ticket lệnh/deal, hướng, khối lượng và giá với Journal. A/C trùng 100% lượt trước khi so từng deal theo thời điểm, lot, giá và chi phí. A/C run_complete=1 và verifier VALID, không có cảnh báo gap quanh lệnh. B giữ NEEDS_CROSS_CHECK cho hai chân mở xuyên khoảng nghỉ theo lịch, chưa có bằng chứng ảnh hưởng lệnh.

| Preset | Vị thế | Deal | Ròng USD | Quote hợp lệ vào / ra | Tổng quote hợp lệ | Trung vị cận có điều kiện tổng | p90 cận có điều kiện tổng |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 17 | 68 | 187,47 | 12/34 và 8/34 | 20/68 | 340–370 | 490–540 |
| B | 24 | 96 | 325,00 | 14/48 và 11/48 | 25/96 | 340–370 | 480–550 |
| C | 16 | 64 | 332,22 | 14/32 và 9/32 | 23/64 | 340–370 | 440–510 |

Chi tiết cận trung vị / p90 theo chiều (point). A vào 340–350 / 440–510, A ra 335–395 / 490–550. B vào 315–360 / 450–510, B ra 350–415 / 550. C vào 340–355 / 440–490, C ra 340–380 / 490–550. Spread bằng 0 là 0/20, 0/25 và 0/23 trong tập xác định.

Tính bằng số thập phân từ cand_list role E, xác minh đúng msc, đếm không bị cắt, lỗi chỉ NA hoặc PAIR_CONFLICT và đa tập Bid/Ask trùng OnTick cho 228/228. Lấy min/max mỗi deal, trung vị thông thường, p90 nearest-rank. Các cận chỉ mô tả trường hợp quote thực thi thuộc tập ứng viên, không xác nhận quote cho 160/228 deal còn PAIR_CONFLICT. 8 deal ra có spread bất biến trong tập ứng viên nhưng vẫn ngoài tập xác định. Không cộng cận spread vào chi phí; ròng tính từ giá khớp và các khoản chi phí Tester. B có swap −0,88 USD. A/C swap 0. Commission và fee 0 trong cả ba lượt.

Đóng bước đo spread tháng 11 với hạn chế trên. Không chọn preset bằng tháng 11. GD1-BACKTEST-PREP chuẩn bị kiểm 01–10/2026, vị thế sau chi phí, expectancy R, walk-forward và lưới độ bền theo GD1-DEC-001. Các kết quả này chưa chấm Cổng 1. Dữ liệu thô giữ ngoài Git.
