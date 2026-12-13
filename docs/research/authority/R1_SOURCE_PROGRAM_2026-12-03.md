# PROMPT GIAO VIỆC — Chương trình tiếp theo của AI Trading Copilot
**Ngày:** 03/12/2026 · **Gửi:** Tech Lead · **Từ:** PO (ủy quyền hướng nghiên cứu cho Cố vấn dự án)

> **Cách dùng:** dán toàn bộ file này vào session của Leader. Đính kèm `GD1_POSTMORTEM.md`, `07_QUY_TAC_LAM_VIEC_MOI.md`, `01_BOI_CANH_DU_AN.md`. Trả lời bằng **tiếng Việt**.
> Quy tắc `07` (không hạn chót, không họp, Leader tự chia task, liên hệ PO bằng văn bản) **vẫn áp dụng**.

---

## 0. Cơ chế ra quyết định mới

PO đã **ủy quyền hướng nghiên cứu** cho Cố vấn dự án (người soạn văn bản này). Các quyết định trong văn bản là **đã chốt**, Leader thực hiện, không cần xin lại.

Leader gửi câu hỏi và báo cáo cổng cho PO; PO chuyển cho Cố vấn khi cần. **Chỉ PO** được quyết định:
1. Bất cứ việc gì dùng **tiền thật** hoặc tài khoản thật.
2. **Phát sinh chi phí** (VPS, dữ liệu trả phí, API trả phí).
3. Quyền truy cập repo (public/private), merge vào `main`.

Mục tiêu chương trình: **tìm một chiến lược có lợi thế bền vững sau chi phí, hoặc chứng minh nhanh và rẻ rằng không tìm được, để không ai mất tiền vì một con số đẹp.** Không có cam kết lợi nhuận; cổng là thước đo duy nhất.

## 1. Quyết định đã chốt

1. **Đóng hẳn EMA 9/20.** Kết luận K1: trước chi phí tối đa +0.04R, winrate ~50%, 3/10 tháng dương; tháng 11 là ngoại lệ thuận lợi. Không preset D, không tách Long/Short, không biến thể khung lớn (chi phí chỉ 0.05–0.07R, không phải nguyên nhân chính). Gắn tag `ema920-closed`.
2. Chạy **hai luồng song song**:
   - **Luồng A — Copilot quản lý rủi ro + nhật ký** (sản phẩm có giá trị chắc chắn).
   - **Luồng B — Chương trình nghiên cứu R1**: kiểm định **đúng hai giả thuyết** đã đặc tả ở mục 3.
3. **Quy tắc dừng của luồng B:** nếu cả hai giả thuyết trượt cổng, **dừng hẳn** nghiên cứu chiến lược tự động. Không có "giả thuyết thứ ba" trong chương trình này.
4. Luồng A **không phụ thuộc** luồng B và tiếp tục dù B dừng.

## 2. Luồng A — Copilot quản lý rủi ro + nhật ký

**Người dùng:** PO, giao dịch tay XAUUSD trên MT5. Copilot **không** phát tín hiệu vào lệnh.

**Phạm vi tối thiểu (v1):**
| Chức năng | Mô tả | Xong khi |
|---|---|---|
| Tính lot | Panel trên chart: nhập/kéo SL → hiển thị lot theo % rủi ro equity (mặc định 0.5%), có tính spread hiện tại | Lot khớp tính tay ở 10 trường hợp test |
| Giới hạn lỗ ngày | Lỗ thực + lỗ thả nổi chạm ngưỡng (mặc định −2% equity) → EA đóng lệnh mới mở và cảnh báo; tuỳ chọn khóa đến hết ngày | Kiểm trên demo |
| Giới hạn chuỗi thua | N lệnh thua liên tiếp (mặc định 3) → cảnh báo + khóa tuỳ chọn | Kiểm trên demo |
| Chặn giờ tin | Lịch tin đỏ (nguồn miễn phí); ±30 phút cảnh báo khi PO mở lệnh | Kiểm với lịch tuần |
| Nhật ký tự động | Ghi mọi lệnh tay: thời gian, hướng, entry, SL ban đầu, lot, R thực, chi phí, thời gian giữ, ghi chú setup (PO chọn nhãn) | Đối soát 100% deal với lịch sử MT5 |
| Báo cáo | Telegram cuối ngày + cuối tuần: số lệnh, winrate, expectancy R, PF, DD, vi phạm quy tắc | Báo cáo 2 tuần demo khớp nhật ký |

Tái sử dụng: khung EA (làm tròn lot, audit), bộ chấm vị thế (chuẩn hoá R sau chi phí), Telegram từ EA v1.0, quy trình build/SHA. Chạy trên máy PO; **không VPS** trừ khi PO duyệt.

**Cổng A:** 2 tuần trên **demo**: không lỗi tính lot, kill-switch kích hoạt đúng mọi lần trong test, nhật ký đối soát 100% deal. Sau đó PO tự quyết dùng trên tài khoản thật (Copilot không đặt lệnh, chỉ cảnh báo/khóa).

## 3. Luồng B — Chương trình nghiên cứu R1

### 3.1 Kỷ luật dữ liệu (bắt buộc)

| Tập | Khoảng | Dùng để |
|---|---|---|
| **DEV** | 01/01/2025 – 31/12/2025 | Xây, kiểm lỗi, lưới độ bền. Được xem nhiều lần |
| **HOLDOUT** | 01/01/2026 – 27/11/2026 | **Một lần duy nhất** cho mỗi giả thuyết, với tham số baseline đã chốt. Không chỉnh sau khi xem |
| **FORWARD** | Từ tuần sau khi qua HOLDOUT | Paper trên demo ≥ 8 tuần |

- Trước khi xử lý DEV, **ghi đặc tả mục 3.2/3.3 vào `docs/research/` và commit**. Hash của commit đó là bằng chứng đặc tả có trước dữ liệu.
- Không được nhìn kết quả HOLDOUT của giả thuyết này để sửa giả thuyết kia.
- Lưới tham số chỉ dùng để **kiểm độ bền**, không để chọn tham số tốt nhất. Holdout luôn chạy **baseline**.

### 3.2 Giả thuyết H1 — Breakout biên độ phiên Á tại giờ mở phiên London

**Lý do kinh tế:** thanh khoản và biến động vàng tăng mạnh khi London mở; biên độ tích lũy phiên Á thường bị phá theo hướng dòng lệnh lớn đầu phiên.

| Thành phần | Luật (baseline) |
|---|---|
| Giờ London mở (LO) | 08:00 giờ Europe/London (07:00 UTC mùa hè, 08:00 UTC mùa đông) |
| Biên độ Á | High/Low các nến M5 từ 00:00 UTC đến trước LO |
| Lọc ngày | Bỏ ngày có biên độ Á < 0.5× hoặc > 2.0× ATR(D1,14) của ngày trước; bỏ ngày có tin đỏ trong [LO, LO+3h] |
| Vào lệnh | Buy stop tại High Á + 0.05×biên độ; Sell stop tại Low Á − 0.05×biên độ; OCO; đặt tại LO; huỷ lệnh chờ sau LO + **3h** |
| SL | **Điểm giữa** biên độ Á |
| TP | **2.0R** |
| Thoát thời gian | Đóng mọi vị thế lúc 20:00 UTC |
| Giới hạn | Tối đa 1 vị thế/ngày |

**Lưới độ bền (18 tổ hợp):** TP ∈ {1.5R, **2R**, 3R} × SL ∈ {**giữa**, cạnh đối diện} × cửa sổ ∈ {2h, **3h**, 4h}.

### 3.3 Giả thuyết H2 — Đảo chiều sau quét thanh khoản (liquidity sweep) tại đỉnh/đáy ngày trước

**Lý do kinh tế:** stop-loss tập trung quanh đỉnh/đáy ngày trước; khi bị quét rồi giá đóng cửa quay lại trong biên, lực mua/bán đẩy giá thường đã cạn (breakout thất bại).

| Thành phần | Luật (baseline) |
|---|---|
| Mức | PDH/PDL theo ngày giao dịch kết thúc lúc 17:00 New York |
| Khung | Nến M15 đã đóng, trong 07:00–17:00 UTC |
| Sweep (Short) | High nến M15 > PDH + **0.1×ATR(M15,14)** và Close < PDH. Long đối xứng với PDL |
| Vào lệnh | Market tại giá mở nến M15 kế tiếp |
| SL | Đỉnh (đáy) của nến sweep + 0.1×ATR(M15,14) |
| TP | **2.0R** |
| Thoát thời gian | Đóng lúc 20:00 UTC |
| Giới hạn | Mỗi mức tối đa 1 vị thế/ngày; tối đa 2 vị thế/ngày; bỏ khung ±30 phút quanh tin đỏ |

**Lưới độ bền (18 tổ hợp):** TP ∈ {1.5R, **2R**, 3R} × độ xuyên ∈ {0.05, **0.1**, 0.2}×ATR × mức ∈ {**PDH/PDL**, PDH/PDL + biên độ phiên Á}.

### 3.4 Mô hình chi phí và công cụ

- **DEV:** ưu tiên tick thật của broker cho 2025. Nếu broker không có tick 2025: dùng nến M1 + spread mô hình = **trung vị spread 2026 theo từng giờ trong ngày × 1.25** (từ dữ liệu GĐ1), cộng slippage 0.02R mỗi lần khớp stop/market. Ghi rõ nguồn trong báo cáo.
- **HOLDOUT:** EA MT5, Strategy Tester, **Every tick based on real ticks**, chế độ AUTO chỉ trong Tester, chi phí đối soát theo deal như GĐ1.
- Được phép viết backtester Python nhanh cho DEV. **Bắt buộc** đối chiếu Python với EA trên 3 tháng DEV: khớp ≥ 95% lệnh trước khi chạy HOLDOUT.
- Rủi ro mỗi lệnh trong mọi mô phỏng: 0.5% equity, vốn 2,500 USD.
- Dùng lại: parity tool, tick tools, bộ chấm vị thế, checklist build/SHA/SET, đối soát deal.

### 3.5 Cổng (áp dụng riêng cho từng giả thuyết, tiêu chí khóa trước)

**Cổng DEV (mở khóa HOLDOUT):** trên DEV 2025, baseline, sau chi phí mô hình:
- ≥ 150 vị thế; PF ≥ 1.30; expectancy > +0.15R;
- ≥ 3/4 quý dương;
- ≥ 12/18 tổ hợp lưới có expectancy > 0, và các tổ hợp kề baseline cũng > 0 (cao nguyên, không phải đỉnh nhọn).
Trượt → giả thuyết **dừng**, không được xem HOLDOUT.

**Cổng HOLDOUT:** trên 2026, baseline, real ticks, sau chi phí thật:
- ≥ 150 vị thế (nếu < 150 → "chưa đủ dữ liệu" = trượt);
- PF ≥ 1.30; expectancy > +0.15R;
- ≥ 6/11 tháng dương; không phụ thuộc một tháng duy nhất (bỏ tháng tốt nhất vẫn có expectancy > 0).

**Cổng FORWARD:** paper trên demo ≥ 8 tuần: expectancy ≥ 50% mức HOLDOUT, không sự cố vận hành chưa xử lý. Qua cổng này → báo cáo PO. **Dùng tiền thật là quyết định riêng của PO.**

Nếu cả H1 và H2 qua HOLDOUT: chạy FORWARD cả hai song song; không gộp danh mục khi chưa qua FORWARD.

### 3.6 Thứ tự công việc

1. Commit đặc tả H1/H2 (mục 3.2–3.5) vào `docs/research/`.
2. Kiểm dữ liệu 2025 (tick hay M1) — báo PO nếu cần PO tải dữ liệu trên MT5.
3. Backtester DEV + test.
4. H1 và H2 qua cổng DEV (độc lập).
5. Viết EA cho giả thuyết qua DEV; đối chiếu Python–EA.
6. HOLDOUT từng giả thuyết, một lần.
7. FORWARD.

## 4. Báo cáo

- Mỗi cổng: báo cáo văn bản như GĐ1 (số liệu, giới hạn dữ liệu, đề xuất ĐI/DỪNG), lưu `docs/gates/`.
- Kết quả trượt là kết quả hợp lệ — báo cáo ngắn, không đề xuất "cứu" bằng tham số mới.
- Luồng A: báo PO khi v1 sẵn sàng chạy demo và khi qua Cổng A.

## 5. Ranh giới tuyệt đối

- Không đặt lệnh tiền thật; AUTO chỉ trong Strategy Tester hoặc demo.
- Không phát sinh chi phí khi PO chưa duyệt.
- Không thêm giả thuyết, không đổi luật baseline sau khi đặc tả đã commit. Lỗi đặc tả (mơ hồ, không lập trình được) → ghi vào `DECISIONS.md` cách hiểu đã chọn **trước** khi chạy DEV, không sau.
- Không commit dữ liệu thật, thông tin tài khoản, token.

## 6. Việc đầu tiên

1. Xác nhận đã đọc; tóm tắt hai luồng trong ≤ 8 dòng.
2. Nêu điểm nào của đặc tả H1/H2 chưa lập trình được rõ ràng → đề xuất cách hiểu, ghi `DECISIONS.md`.
3. Gắn tag `ema920-closed`, tạo task hai luồng trong `docs/TASKS.md`.
4. Gửi PO một checklist gộp nếu cần dữ liệu từ MT5 (tick/M1 2025, lịch tin).
