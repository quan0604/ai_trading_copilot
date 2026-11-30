# Hướng dẫn feed comparison — GD0-DATA-003

`tools/feed_compare.py` so sánh OHLC M5 TradingView với một file `BAR` của EA 1.1 theo timestamp đóng nến UTC. Công cụ chỉ báo chênh lệch và timestamp thiếu; không tự dịch giờ, chọn broker hoặc kết luận feed nào tốt hơn.

## Chuẩn bị dữ liệu PO

1. Trên TradingView, chọn đúng symbol/feed và khung M5; xuất CSV OHLC cho cùng khoảng lịch sử cần so sánh. Giữ các cột `time,open,high,low,close`. Ghi lại provider (ví dụ prefix `OANDA:`), chart timezone, ý nghĩa cột `time` là giờ mở hay giờ đóng nến, và thời điểm đầu/cuối dữ liệu.
2. Lưu nguyên file CSV TradingView trong `data/` cục bộ, không commit. Không sửa tay timestamp hoặc giá.
3. Trên MT5 Strategy Tester, xác nhận Symbol, Period=M5, Tester=1, Mode=PAPER, CONFIG_ID và RUN_ID. Xuất file `EMA920_v11_<CONFIG_ID>_<RUN_ID>_BAR.csv` cùng META/SUMMARY của lần chạy; giữ nguyên file xuất trong `data/` cục bộ.
4. Ghi Strategy Properties và cấu hình symbol/feed đã dùng. Nếu so sánh trong audit window, ghi rõ `[auditFrom, auditTo)` theo UTC milliseconds. Đồng thời ghi first/last chart history và trạng thái vị thế/equity đầu kỳ. EA META `start_state_position=FLAT` mô tả trạng thái EA replay, không chứng minh trạng thái Pine tại `auditFrom`.
5. Khi gửi dữ liệu cho Quant, kèm file TradingView OHLC, file EA BAR, CONFIG_ID/RUN_ID, symbol/feed, timezone/time convention, khoảng thời gian và checklist trên. Không gửi credentials hoặc thông tin tài khoản.

## Chạy

Nếu TradingView `time` là thời điểm mở nến và đã có timezone trong timestamp:

```powershell
python tools\feed_compare.py --tv-csv data\tv_m5.csv --ea-bar data\EMA920_v11_V31-A-20261127_1793600000_BAR.csv --tv-time-is open --out reports\feed_compare_A.json
```

Nếu timestamp TradingView không có timezone, phải khai báo chart timezone IANA hoặc UTC offset. Ví dụ chart dùng UTC+7:

```powershell
python tools\feed_compare.py --tv-csv data\tv_m5.csv --ea-bar data\EMA920_v11_V31-A-20261127_1793600000_BAR.csv --tv-time-is open --tv-utc-offset 7 --out reports\feed_compare_A.json
```

Nếu cột `time` là thời điểm đóng nến, truyền `--tv-time-is close`. Mặc định là `open`; công cụ cộng đúng 5 phút để chuẩn hóa về close. Cột mặc định là `time,open,high,low,close`; dùng `--tv-time-column`, `--tv-open-column`, `--tv-high-column`, `--tv-low-column`, `--tv-close-column` nếu export đặt tên khác.

`--tv-timezone` và `--tv-utc-offset` chỉ áp dụng cho timestamp không có offset. Công cụ từ chối timestamp naive nếu thiếu khai báo timezone. Epoch giây và epoch milliseconds đều được nhận diện; timestamp đầu ra được chuẩn hóa sang milliseconds UTC và phải căn M5.

## Đọc báo cáo

- `coverage_pct`: tỷ lệ nến có timestamp đóng tương ứng ở mỗi nguồn.
- `ohlc_abs_price_difference`: chênh lệch tuyệt đối riêng Open/High/Low/Close và gộp; mỗi phân phối báo median, p95 và max. Percentile dùng nội suy tuyến tính.
- `indicator_abs_differences`: ATR14, EMA9 và EMA20; ATR dùng True Range/Wilder RMA với seed SMA 14 bars, EMA dùng đệ quy bắt đầu từ close đầu mỗi nguồn. Đây là chỉ số so sánh hai chuỗi giá, không thay thế bằng chứng parity của Pine/EA.
- `crosses`: số giao cắt EMA9/EMA20 mỗi feed và số sự kiện trùng timestamp + hướng. Các timestamp unmatched được liệt kê.
- `missing_candles`: số nến chỉ có ở một feed và tối đa 10 close timestamp ví dụ cho mỗi phía.
- `timezone_suspicion.candidate_offsets_only`: các độ dịch nửa giờ giúp tăng số timestamp khớp. Đây chỉ là giả thuyết để kiểm tra chart timezone; công cụ không áp dụng offset.

Kết quả rỗng hoặc ít nến vẫn chỉ là chẩn đoán. Độ lệch timestamp có thể do timezone, session, lịch nghỉ, export thiếu, hoặc dữ liệu khác nhau; cần xem lại nguồn và thời điểm trước khi phân loại. Không có dữ liệu PO thật trong fixture/CI, và không xếp hạng broker/feed.
