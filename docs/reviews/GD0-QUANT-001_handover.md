# GD0-QUANT-001 — Pine v3.1.1 Preset Freeze

- **Task ID:** GD0-QUANT-001
- **Status:** STANDBY — WAITING FOR TRADINGVIEW COMPILE
- **Ngày bàn giao:** 2026-11-30 (Asia/Ho_Chi_Minh)
- **Workspace:** `C:\ai-trading-copilot-worktrees\gd0-quant-preset`
- **Environment:** Windows PowerShell; static source/config checks. TradingView compile: **UNVERIFIED**.
- **Git remote:** `https://github.com/quan0604/ai_trading_copilot.git`
- **Branch:** `feature/gd0-quant-preset`
- **Base commit:** `4765926ff2b42bf54473a3d1406a2b969ca8b582`
- **Implementation commit SHA:** `b36f332364e1195785258710e1b6df8d5adbfb3a`
- **Draft PR:** [#1 — GD0-QUANT-001: Pine v3.1.1 preset freeze](https://github.com/quan0604/ai_trading_copilot/pull/1), target `main` — giữ Draft

## Deliverables

- Pine v3.1.1: [`src/pine/EMA_9_20_Cross_Pro_v3.1.1.pine`](../../src/pine/EMA_9_20_Cross_Pro_v3.1.1.pine)
- Fixture Pine v3.1.1 SYNTHETIC: [`pine_audit_v311_SYNTHETIC.txt`](../../tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt)
- AUDIT2 contract: [`docs/contracts/pine_audit2_v311.md`](../contracts/pine_audit2_v311.md)
- Full preset mapping: [`GD0-QUANT-001_preset_mapping.md`](GD0-QUANT-001_preset_mapping.md)
- Diff review: [`GD0-QUANT-001_diff_review.md`](GD0-QUANT-001_diff_review.md)
- Hash evidence: [`GD0-QUANT-001_SHA256SUMS.txt`](GD0-QUANT-001_SHA256SUMS.txt)


## Leader Review R1

- **Verdict:** CONDITIONAL PASS tại reviewed HEAD `c0d6732f26c7ac7929eb4b442d172c56bf7d435b`.
- Leader chấp nhận ba thay đổi metadata/log/version và không phát hiện thay đổi logic giao dịch trong phần từ `INDICATORS` trở xuống.
- Follow-up của R1 chỉ bổ sung tài liệu schema, xác nhận checklist PO, audit input ngoài JSON và fixture SYNTHETIC. File Pine phải giữ nguyên SHA-256 hiện có.
- PR #1 vẫn Draft. Không bật Auto-fix, không bật auto-merge và không merge. Trạng thái task tiếp tục là `STANDBY — WAITING FOR TRADINGVIEW COMPILE`.

## Acceptance Criteria

| Tiêu chí | Kết quả | Bằng chứng / giới hạn |
|---|---|---|
| A/B khớp toàn bộ trường cài đặt JSON | PASS — kiểm tra tĩnh | 59 trường mỗi preset đối chiếu đúng giá trị, tên biến hiệu lực và kiểu Pine; mapping đầy đủ ở tài liệu riêng. |
| Custom giữ mặc định/hành vi gốc | PASS — kiểm tra tĩnh | Toàn bộ 83 khai báo input gốc (mặc định, min/max, step, options, tooltip và group) khớp baseline sau khi chuẩn hóa tên Custom; mã chiến lược sau khối input không đổi. |
| CONFIG_ID đúng | PASS — kiểm tra tĩnh | A=`V31-A-20261127`, B=`V31-B-20261130`, Custom=`CUSTOM`; cuối META và cuối POSITION. |
| Logic giao dịch không đổi | PASS — review diff tĩnh | Không đổi ORDER/FILL/LEG/CANDIDATE; POSITION giữ trường cũ và thứ tự cũ, chỉ nối CONFIG_ID cuối dòng. Resolver input là phần thay đổi hiệu lực có chủ đích theo preset. |
| Schema log rõ ràng | PASS | META=18 và POSITION=32 trường tính sau tiền tố AUDIT2 (có tính kind); fixture SYNTHETIC hợp schema và CONFIG_ID nằm cuối META/POSITION. |
| Strategy Properties khớp JSON | PASS — kiểm tra khai báo | Capital, pyramiding, fill on close, slippage, commission, calc on every tick và bar magnifier giữ đúng cấu hình JSON. |
| Input ngoài JSON không làm đổi preset A/B | PASS — rà soát tĩnh | Chín research input ngoài JSON được cố định về default Pine v3.1 khi chọn A/B; 15 input còn lại chỉ điều khiển log/chart/alert. |
| Kiểu và qualifier Pine v6 | PASS — review tĩnh; compile UNVERIFIED | Resolver chỉ kết hợp literal với input; Pine v6 cho phép qualifier input ở các đối số tương ứng. Chưa chạy TradingView compiler. |
| Baseline nguyên vẹn | PASS — SHA-256 | Pine, MQL5 và JSON khớp các hash tại `baseline/SHA256SUMS.txt`; không sửa file baseline. |
| Commit và Draft PR | PASS | Commit triển khai `b36f332364e1195785258710e1b6df8d5adbfb3a`; Draft PR #1 về `main`, chưa merge. Follow-up R1 chỉ đổi docs/fixture. |

## Diff review

Diff đầy đủ và giới hạn thay đổi ở [`GD0-QUANT-001_diff_review.md`](GD0-QUANT-001_diff_review.md). Summary:

- Pine: thêm Preset và resolver; A/B đọc đủ 59 giá trị JSON; Custom dùng inputs Pine gốc; các input research chưa có trong JSON giữ mặc định Pine cho A/B.
- Cập nhật phiên bản trong header/title/META/alert. Strategy Properties tĩnh giữ nguyên.
- META nối CONFIG_ID làm trường cuối; POSITION nối CONFIG_ID làm trường cuối theo quy tắc repo. Không đổi các trường có sẵn, thứ tự hoặc ý nghĩa.
- Không sửa `CHANGELOG.md`, baseline Pine/MQL5, `02_CONFIG_PRESETS.json`, hoặc code tính tín hiệu/ORDER/FILL/LEG/POSITION/CANDIDATE.

## Hướng dẫn PO compile và xuất log A/B

Thực hiện riêng từng preset và dùng cùng một symbol/feed, chart M5, standard candles cho hai lần chạy. Đánh dấu từng mục và điền giá trị thực tế để Data Engineer biết chính xác lịch sử, môi trường và trạng thái khởi điểm.

| Xác nhận | Mục PO cần ghi nhận | Giá trị/ghi chú bắt buộc |
|---|---|---|
| ☐ | Strategy Properties | Xác nhận cho cả A/B: Initial capital 2500 USD; default order size Fixed 1; pyramiding 0; process orders on close bật; calc on order fills tắt; calc on every tick bật; Bar Magnifier tắt; slippage 5 ticks; commission cash per contract = 0; margin long/short = 1. |
| ☐ | Audit window | Ghi và giữ nguyên: `2026-11-01T17:00:00Z` inclusive đến `2026-11-27T17:00:00Z` exclusive; tương ứng 02/11 00:00 đến trước 28/11 00:00 giờ Việt Nam. |
| ☐ | Symbol/feed và chart | Ghi nguyên `tickerid` trong META; chart XAUUSD M5, standard candles; dùng cùng feed/chart cho A và B. |
| ☐ | Chart history | Ghi timestamp nến sớm nhất đang tải; xác nhận có lịch sử trước auditFrom, cùng lịch sử cho A/B, không dùng Bar Replay. Pine `ready` ở A/B dùng `bar_index > 200`; cần bảo đảm hơn 200 nến M5 trước khi tín hiệu được xét và báo nếu lịch sử bị giới hạn/gapped. |
| ☐ | Trạng thái đầu kỳ | Xác nhận tại bar đầu tiên được nạp Pine khởi tạo flat (`inPos=false`, không có vị thế strategy). Tại auditFrom, kiểm tra Strategy Tester/List of Trades còn vị thế mở từ trước hay không; ghi `NONE`, hoặc pKey/entry time, hoặc `UNVERIFIED`. META không chứa snapshot trạng thái tại auditFrom. |


1. Mở Pine Editor trên TradingView, dán nội dung `src/pine/EMA_9_20_Cross_Pro_v3.1.1.pine`, lưu script với tên `EMA 9/20 Cross Pro v3.1.1`, rồi bấm Add to chart/Compile. Ghi rõ kết quả compile; nếu lỗi, gửi nguyên văn lỗi compiler và ảnh Pine Editor.
2. Chọn chart XAUUSD M5, ghi lại đầy đủ symbol/feed hiển thị. Giữ Strategy Properties như JSON: initial capital 2500 USD, pyramiding 0, process orders on close bật, slippage 5 ticks, commission 0, calc on every tick bật, Bar Magnifier tắt.
3. Trong Settings → Inputs, đặt `Log từ (UTC)` thành `2026-11-01 17:00:00 UTC` và `Log đến (UTC, exclusive)` thành `2026-11-27 17:00:00 UTC`. Khoảng này tương ứng thời gian đóng nến từ 02/11 đến hết 27/11 theo Asia/Ho_Chi_Minh; mốc kết thúc là exclusive.
4. Chọn Preset `A`, áp dụng input để strategy tính lại. Mở Pine Logs và lưu toàn bộ output, gồm các dòng `AUDIT2,` và warning. Xác nhận META có version `3.1.1` và `CONFIG_ID=V31-A-20261127` ở trường cuối; giữ cả `RESEARCH_SUMMARY`, `SUMMARY` và warning `GAP`/`NO_FILL` nếu có.
5. Lưu file thành `AUDIT2_V31-A-20261127_20261102-27_HCM.log`.
6. Chọn Preset `B`, áp dụng để tính lại, lặp lại việc lưu và kiểm tra META với `CONFIG_ID=V31-B-20261130`. Lưu thành `AUDIT2_V31-B-20261130_20261102-27_HCM.log`.
7. Gửi lại hai file log và kết quả compile (nếu compiler báo lỗi, kèm ảnh). Đặt log thô trong `data/tradingview/` ở máy làm việc; không commit log thô vào repository. Nếu `SUMMARY` hoặc `RESEARCH_SUMMARY` thiếu, hoặc có `GAP`, ghi nhận run chưa đủ để QA.

Không thay đổi input của các trường JSON khi chọn A/B; UI còn hiện input Custom nhưng giá trị hiệu lực do resolver lấy từ preset đóng băng. Audit range là tham số log, không đổi logic giao dịch.

## Backlog — chưa sửa

- Xác minh hành vi pivot S/R khi high/low bằng nhau giữa Pine và EA theo checklist requirements mục 6.8.
- Đối chiếu fill/SL/TP trong `process_orders_on_close` và slippage 5 ticks với feed MT5 khi có dữ liệu PO; không sửa logic Pine ở task này.
- Kiểm tra tính đầy đủ của Pine Logs qua META, GAP, SUMMARY trước khi Data Engineer chạy parity.

## Changelog riêng GD0-QUANT-001

Ngày 2026-11-30; thay đổi chỉ trên `feature/gd0-quant-preset`; lý do: đóng băng A/B theo JSON và cung cấp contract log cho Data Engineer. Follow-up Leader Review R1: chỉ bổ sung count schema, parser/fixture guidance, fixture SYNTHETIC, phân loại input ngoài JSON và capture checklist PO; không sửa Pine logic. R1 file-level hash trước/sau ghi trong `GD0-QUANT-001_SHA256SUMS.txt`; fixture là file mới (trước R1: `ABSENT`), các tài liệu giữ nguyên lịch sử và chỉ có thay đổi nêu trong R1. Baseline hashes trước/sau:

| Baseline file | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` | giống trước |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` | giống trước |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` | giống trước |

## Git status tại bàn giao

Mã nguồn triển khai ở commit `b36f332364e1195785258710e1b6df8d5adbfb3a`; Leader Review R1 được thực hiện tại HEAD `c0d6732f26c7ac7929eb4b442d172c56bf7d435b`. Follow-up R1 chỉ đổi tài liệu và fixture SYNTHETIC. Draft PR #1 vẫn Draft; sau push, worktree sạch. Không staged/commit các file chưa track trong workspace chính `C:\AI Trading Copilot`.
