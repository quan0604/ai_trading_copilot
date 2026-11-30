# Bối cảnh dự án — AI Trading Copilot (EMA 9/20 Pro v3.1, XAUUSD M5)

Cập nhật: 30/11/2026. Tài liệu thiết kế đầy đủ (bản sống, có thể đã thay đổi): https://claude.ai/artifact/Rr34dPCAF3V9CaMJBmHmjA (tab "Kế hoạch triển khai" chứa bảng công việc).

## 1. Dự án là gì

Có một strategy Pine Script v6 trên TradingView ("EMA 9/20 Cross Pro v3.1") giao dịch XAUUSD khung 5 phút. Chủ dự án (PO, một day trader ở Việt Nam, UTC+7) muốn biến nó thành **Trading Copilot**:

1. Bot chạy native trên MT5, báo tín hiệu ngay khi nến đóng (push MT5 / Telegram), không cần trả phí alert của TradingView.
2. Nhật ký + dashboard đo hiệu suất thật so với backtest.
3. Về sau: một lớp AI soát tín hiệu (chỉ được VETO / giảm rủi ro, không tạo lệnh).

**Mục đích cốt lõi trước mắt không phải xây bot, mà là kiểm chứng xem chiến lược có lợi thế thật hay không.**

## 2. Lịch sử và phát hiện đã thống nhất

- TradingView 02–27/11/2026 với preset A: 16 vị thế, thắng 14 (87.5%), Net +271.25 USD trên vốn 2,500, PF 8.171, DD 0.96%. TradingView đếm 28/32 vì mỗi vị thế tách 2 leg (TP1 + RUN).
- Winrate cao chủ yếu do **cấu trúc quản lý lệnh**: TP1 = 1R chốt 50%, sau đó SL dời BE + 0.05R → phần runner gần như không thể lỗ. "Thắng" ≈ giá chạm +1R trước −1R. Lệnh thắng trung bình nhỏ (~1.1R ước tính).
- **Mẫu rất nhỏ**: 14/16 → khoảng tin cậy 95% (Wilson) của winrate ≈ 64–96%. Chỉ 3–4 tuần, một chế độ thị trường.
- Backtest TradingView **không có spread**, commission 0, Bar Magnifier OFF.
- PO từng tự port sang MT5 và kết quả "một trời một vực". Các nguyên nhân nghi vấn: ATR của MT5 (`iATR`) là SMA trong khi Pine `ta.atr` là RMA; lệch múi giờ phiên (giờ VN vs giờ server); spread; Pine khớp ở giá đóng nến (`process_orders_on_close`) còn MT5 khớp ở giá mở nến sau; tài khoản netting gộp 2 leg; và có thể chiến lược đơn giản là không có lợi thế ngoài tháng 11.
- Ngày 30/11 PO gửi cấu hình mới **B** (bỏ lọc EMA200, bật Entry Extension ≤ 0.75 ATR, swing lookback 20, phiên tới 00:00, rủi ro 0.8%). Cả A và B đều được chỉnh trên cùng dữ liệu tháng 11 → **nguy cơ overfit**. Quyết định: **đóng băng A và B, chọn bằng dữ liệu 01–10/2026**.

## 3. Nguyên tắc không được vi phạm

1. File Pine là **nguồn sự thật** về logic. Prompt/tài liệu mâu thuẫn với code thì code thắng — và phải báo lại.
2. **Không tối ưu tham số, không thêm bộ lọc** trong baseline. Ý tưởng cải tiến ghi vào backlog.
3. Winrate luôn báo cáo **theo vị thế** kèm khoảng tin cậy + expectancy (R/lệnh). Winrate đơn lẻ vô nghĩa.
4. Không bịa số liệu; mọi con số tính từ file log/report.
5. Không đặt lệnh tiền thật, không kết nối tài khoản thật. Đây là nghiên cứu kỹ thuật, không phải lời khuyên đầu tư.
6. Nói thẳng nếu chiến lược không có lợi thế. "Dừng" ở một cổng là kết quả hợp lệ.

## 4. Kiến trúc mục tiêu (tóm tắt)

MT5 EA (feed broker, nến đóng) → Rule engine v3.1 (giống hệt Pine) → Lớp an toàn bằng code (kill-switch, spread, tin) → Feature builder (gói bối cảnh JSON) → AI reviewer (APPROVE/REDUCE/VETO, timeout 4s → dự phòng) → Bộ quyết định → Lệnh MT5 / Telegram / Nhật ký + Dashboard. AI đứng sau cùng, không thể tạo lệnh mà luật chưa cho phép.

## 5. Lộ trình và cổng

| Giai đoạn | Tuần (tuần 1 = 30/11/2026) | Nội dung | Cổng |
|---|---|---|---|
| **0** | 1 | Đóng băng preset A/B, EA v1.1, đối chiếu EA với TradingView | Tín hiệu EA khớp TradingView ≥ 90% cho cả A và B |
| 1 | 2–4 | Backtest tick thật 01–10/2026, walk-forward, lưới độ bền | ≥ 150 vị thế, PF sau chi phí ≥ 1.3, expectancy > +0.15R, 01–10/2026 tự nó dương, tham số lân cận cũng có lãi |
| 2 | 5–8 | Bot tín hiệu, Telegram, VPS, paper song song A/B | 4 tuần ổn định, live lệch backtest ≤ 30% |
| 3 | 9–16 | Dashboard, điểm chất lượng bằng code, AI shadow | ≥ 60 tín hiệu shadow, VETO kém hơn APPROVE ≥ 0.3R |
| 4 | 17+ | Demo có AI, rồi live 0.25%/lệnh | Expectancy demo không thấp hơn backtest quá 30% |

## 6. Các điểm dễ lệch giữa Pine và MT5 (checklist kỹ thuật)

| # | Điểm | Pine | Cách xử lý ở MT5 |
|---|---|---|---|
| 1 | ATR | `ta.atr` = RMA (Wilder) của TR | Tự tính RMA; không dùng `iATR` |
| 2 | EMA seed | `ta.ema` khởi tạo bằng SMA `len` nến đầu | Tự tính giống vậy; warmup ≥ 1,500 nến |
| 3 | Choppiness | `100*log10(sum(TR,14)/(HH14−LL14))/log10(14)`, range=0 → 100 | Tự tính |
| 4 | Phiên | Giờ **mở nến** theo Asia/Ho_Chi_Minh; `0600-0000` = tới nửa đêm | Quy đổi giờ server → UTC → UTC+7; server thường GMT+2/+3 theo DST Mỹ |
| 5 | Whipsaw | `prevX` = số cắt trong 20 nến (tính cả nến hiện tại) − cắt hiện tại, chụp lại tại nến cắt | Giống hệt |
| 6 | Cửa sổ tín hiệu | Nến cắt + tối đa 3 nến sau; `upUsed` chỉ = true khi thực sự vào lệnh | Giống hệt |
| 7 | Swing SL | So sánh KHÔNG chặt (bằng nhau vẫn là pivot); min low từ nến hiện tại tới swing gần nhất | Giống hệt |
| 8 | Pivot S/R | `ta.pivothigh/low(10,10)`, tối đa 80 mức, tuổi ≤ 150 nến; hành vi khi **giá bằng nhau** cần kiểm chứng | Đối chiếu với log TradingView |
| 9 | PDH/PDL | `request.security("D", high[1])` theo phiên feed TradingView | D1 của broker; kiểm tra ranh giới ngày |
| 10 | Khớp lệnh | Close nến tín hiệu + 5 tick | Mô phỏng ở chế độ PAPER; ghi riêng giá fill thật ở AUTO |
| 11 | Hai leg | 2 bracket OCA (TP1 / RUN) | Tài khoản hedging, 2 position |
| 12 | Dời SL | Chỉ ở lúc đóng nến, sau khi leg TP1 đóng bằng take-profit | Giống hệt |
| 13 | Entry Extension (preset B) | `abs(close − EMA9)/ATR ≤ 0.75` | **EA v1.0 CHƯA CÓ** — phải thêm |
| 14 | Feed | Feed TradingView (vd OANDA) ≠ feed broker | Ghi nhận như nguyên nhân lệch hợp lệ |

## 7. Tài sản hiện có

- `03_EMA_9_20_Cross_Pro_v3.1.pine`: strategy gốc (mặc định trong code KHÁC preset — dùng `02_CONFIG_PRESETS.json`). Có log `AUDIT2` (META, CANDIDATE, ORDER, FILL, LEG, POSITION) rất hữu ích cho đối chiếu.
- `04_EMA920_Pro_v31_Bot_v1.0.mq5`: EA port đầu tiên (chưa từng được compile trong môi trường có MetaEditor). Có chế độ PAPER (mô phỏng broker emulator TradingView) và AUTO TRADE (hedging, 2 position), push/Telegram, log CSV `EMA920_v31_log.csv` trong `Common\Files`. Mặc định = preset A. Thiếu: Entry Extension, chọn preset, CONFIG_ID.
