# Hợp đồng schema AUDIT2 — Pine v3.1.1

Áp dụng cho `src/pine/EMA_9_20_Cross_Pro_v3.1.1.pine`. Luồng log là text từng dòng, phân tách trường bằng dấu phẩy; không có hàng tiêu đề. Mỗi bản ghi bắt đầu bằng `AUDIT2,<TYPE>`. Hãy đọc trường theo thứ tự cố định dưới đây. Giá trị số không có/không áp dụng được ghi `NA`; boolean, enum và lý do lọc được ghi dưới dạng text.

## META và CONFIG_ID

Cách đếm cho Data Engineer: số trường “sau tiền tố `AUDIT2`” tính cả loại bản ghi. Vì vậy `META` có **18 trường** sau `AUDIT2` (toàn dòng 19 cột), còn `POSITION` có **32 trường** sau `AUDIT2` (toàn dòng 33 cột). Trong đó trường cuối của cả hai là CONFIG_ID theo quy định riêng của từng dòng.

Một dòng `META` được phát ra ở nến đầu tiên khi `auditLog` bật. Các trường META cũ giữ nguyên thứ tự và ý nghĩa. `CONFIG_ID` là trường mới ở cuối dòng.

| Vị trí trong dòng đầy đủ | Trường | Ý nghĩa |
|---:|---|---|
| 1 | `AUDIT2` | Tiền tố luồng |
| 2 | `META` | Loại bản ghi |
| 3 | `version` | `3.1.1` |
| 4 | `tickerid` | Symbol/feed TradingView |
| 5 | `timeframe` | Khung thời gian chart |
| 6 | `timezone` | Múi giờ metadata của symbol/chart |
| 7 | `currency` | Đồng tiền của symbol |
| 8 | `mintick` | Bước giá nhỏ nhất |
| 9 | `pointvalue` | Giá trị mỗi point của symbol |
| 10 | `mincontract` | Khối lượng hợp đồng nhỏ nhất |
| 11 | `qtyStep` | Bước khối lượng hiệu lực |
| 12 | `riskPct` | Phần trăm rủi ro hiệu lực |
| 13 | `modelSlipTicks` | Số tick slippage được cấu hình cho market/stop |
| 14 | `extraStopPx` | Khoảng đệm giá stop bổ sung |
| 15 | `feeReserve` | Dự phòng phí mỗi đơn vị |
| 16 | `initialCapital` | Vốn ban đầu của strategy |
| 17 | `auditFrom` | Bắt đầu log, Unix milliseconds UTC, tính cả mốc này |
| 18 | `auditTo` | Kết thúc log, Unix milliseconds UTC, không tính mốc này |
| 19 | `CONFIG_ID` | `V31-A-20261127`, `V31-B-20261130`, hoặc `CUSTOM` |

`CONFIG_ID` lấy từ Preset đã chọn. Dòng `POSITION` cũng mang ID ở trường cuối. Các bản ghi khác trong cùng lần chạy được gắn với ID ở dòng META duy nhất của lần chạy đó. Không ghép log A và B thành một luồng nếu không giữ ranh giới META riêng cho mỗi lần chạy.

## Nguồn tín hiệu và khóa liên kết

- `ORDER` là bản ghi chuẩn để xác định tín hiệu đã qua điều kiện và tạo lệnh. Không có bản ghi `AUDIT2,SIGNAL`. `CANDIDATE` chỉ dùng chẩn đoán, không được tính thành tín hiệu hoặc vị thế.
- `pKey` là `time_close` của nến tín hiệu: Unix epoch timestamp, milliseconds, UTC. Nó chỉ thời điểm đóng nến tín hiệu, không phải thời điểm khớp lệnh hoặc đóng vị thế.
- `ORDER`, `FILL`, `POSITION` có `pKey` là trường đầu tiên sau loại bản ghi. `LEG` có cùng `pKey` nếu thuộc vị thế được theo dõi; leg không khớp vị thế dùng `NA`.
- Trước hết ghép bản ghi bằng `pKey`. `pBar` là `bar_index` riêng của chart, hữu ích để chẩn đoán nhưng không phải timestamp dùng chung giữa các nguồn.
- Một vị thế có thể có hai dòng `LEG` (TP1 và runner). Hãy đếm một tín hiệu theo `ORDER`/`POSITION` có cùng `pKey`; không đếm mỗi `LEG` thành một tín hiệu độc lập.

## Thứ tự trường của từng loại bản ghi

Tên dưới đây theo đúng thứ tự sau `AUDIT2,<TYPE>`.

| Loại | Các trường theo thứ tự |
|---|---|
| `RESEARCH_CONFIG` | `rStructure, rPivot, rAge, rSlopeMode, rSlopeN, rSlopeMin, rUseTrendSlope, rTrendN, rUseExt, rExtMax, rUseMom, rBodyMin, rCloseMin, rUseDI, rReMode, rCooldown, rReLookback, useSep, sepMin, useWhip, maxPrevX, whipLen, useRoom, minRoomR, maxSLATR` |
| `CANDIDATE` | `timeClose, barIndex, direction, crossBar, result, rejectReasons, oldGate, close, ATR, emaGapATR, slopeFast, slopeSlow, slopeTrend, structureState, H1, H2, L1, L2, extensionATR, bodyATR, directionalCloseLocation, roomR, stopRiskATR, previousCrossCount, chop, ADX, DIPlus, DIMinus, lossBar, breakLevel, reentryLock` |
| `ORDER` | `pKey, pBar, direction, signalClose, plannedEntry, initialSL, plannedQty, TP1Qty, runnerQty, riskBudget, TP1, runnerTP, ATR, plannedRisk, nearestSR, roomR, allInRiskCash, FXRate` |
| `FILL` | `pKey, entryTime, actualEntry, fillDelta, filledQty, riskToInitialSL, riskCash, allInRiskCash, riskBudget, roomAtFill, TP1AfterFill, runnerTPAfterFill` |
| `LEG` | `pKeyOrNA, closedTradeIndex, entryTime, exitTime, entryId, exitId, exitReason, qty, entryPrice, exitPrice, profit, commission, maxRunup, maxDrawdown, slSnapshot, TP1Snapshot, runnerTPSnapshot` |
| `POSITION` | `pKey, entryTime, exitTime, direction, signalClose, plannedEntry, actualEntry, initialSL, finalSL, TP1, runnerTP, plannedQty, filledQty, summedLegQty, riskCash, allInRiskCash, riskBudget, netPnL, R, summedLegProfit, summedLegFees, legCount, roomAtPlanR, roomAtFillR, plannedRiskATR, filledRiskATR, TP1Hit, noSplit, recovery, closedDelta, CONFIG_ID` |
| `RESEARCH_SUMMARY` | `candidateBars, acceptedBars, rejectedBars, rejectedByNewGate, lastRejectReasons` |
| `SUMMARY` | `closedPositions, strategyClosedTrades, aggregateNetPnL, strategyNetProfit, openPositionSize, inPosition, unownedLegs, legGaps, exitQtyMismatches, overBudgetLosses, rejectedOrders, recoveryPositions, overBudgetPositions, fillMismatches, qtyMismatches` |

Ngoài ra có các dòng cảnh báo mang tiền tố `AUDIT2,`:

- `GAP,seenClosed,firstNew`: buffer giao dịch đã đóng của TradingView nhảy qua các chỉ số chưa được xử lý; một số bản ghi leg bị bỏ qua.
- `NO_FILL,pKey,pBar`: lệnh market đã được tạo nhưng không quan sát được fill ở lần tính toán chuẩn tiếp theo.
- `SIZE_REJECT,timeClose,direction,qty,distance,riskCash`: ứng viên qua bộ lọc tín hiệu nhưng bước tính khối lượng không tạo được lệnh.

`QTY_MISMATCH` là cảnh báo riêng, không có tiền tố `AUDIT2,`. Nếu xuất toàn bộ Pine Logs, hãy giữ lại dòng này.

## Phân biệt các mức SL/TP

1. **Mức dự kiến lúc tạo lệnh:** `ORDER.plannedEntry`, `ORDER.initialSL`, `ORDER.TP1`, `ORDER.runnerTP` là kế hoạch tại nến tín hiệu. `signalClose` là giá đóng nến dùng để lập kế hoạch; `plannedEntry` đã gồm slippage mô hình hiện có.
2. **Sau khi khớp:** `FILL.actualEntry` là giá fill emulator quan sát được. `riskToInitialSL` và `riskCash` được tính từ giá này tới stop ban đầu. Các trường TP1/runner trong `FILL` được tính lại theo fill thực tế nếu mục tiêu đó chưa khớp. `FILL` không có trường stop riêng sau fill; dùng `POSITION.initialSL` để xem stop gốc.
3. **Trạng thái cuối/quản lý:** `POSITION.finalSL` là stop cuối cùng Pine theo dõi khi tổng vị thế đóng; nó có thể đã qua logic BE/trailing hiện có. `POSITION.TP1` và `runnerTP` là các mức mục tiêu cuối Pine theo dõi. `LEG.exitPrice` và `exitReason` là kết quả thực tế từng leg; trường SL/TP trong `LEG` là snapshot lúc leg được đối chiếu. Không thay giá thoát thực tế bằng mức dự kiến.

## Fixture SYNTHETIC và cập nhật parser Data Engineer

Fixture mẫu đầy đủ, chỉ dùng dữ liệu bịa đặt: [`pine_audit_v311_SYNTHETIC.txt`](../../tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt). Fixture kiểm tra META 18, POSITION 32, CONFIG_ID ở cuối hai dòng đó, cùng độ dài ORDER/FILL/LEG chưa đổi.

Parser Data Engineer tại snapshot GD0-DATA-001 còn theo baseline v3.1: `PINE_LEN["META"]=17` và `PINE_LEN["POSITION"]=31`. Khi cập nhật parser/test fixture sang v3.1.1, đổi hai độ dài thành 18 và 32; ORDER=19, FILL=13, LEG=18 vẫn giữ nguyên. Builder META phải nối CONFIG_ID sau `auditTo` (không thay ticker/feed), builder POSITION phải nối CONFIG_ID sau `closedDelta`. Xác minh `CONFIG_ID` tại đúng trường cuối, không chỉ tìm token ở bất kỳ vị trí nào.

## Phát hiện log thiếu hoặc bị cắt

Trước khi xem một lần chạy là đầy đủ, thực hiện các bước sau:

1. Xác nhận đầu log có một dòng `META` với version `3.1.1`, ticker/timeframe đúng và `CONFIG_ID` mong đợi ở trường cuối.
2. Xác nhận các bản ghi lịch sử cuối có cả `RESEARCH_SUMMARY` và `SUMMARY`. Thiếu một trong hai thì xuất lại; log có thể bị cắt hoặc strategy chưa tính lại tới cuối lịch sử.
3. Tìm toàn bộ file log với `AUDIT2,GAP,`. Có dòng GAP hoặc `SUMMARY.legGaps > 0` nghĩa là thiếu chi tiết một số leg. Không suy ngược các leg bị thiếu từ tổng vị thế.
4. Giữ các cảnh báo `NO_FILL`, `SIZE_REJECT`, `QTY_MISMATCH`; chúng giải thích vì sao ứng viên/lệnh/fill/khối lượng không có vị thế hoàn tất tương ứng.
5. Ghép `ORDER`, `FILL`, `POSITION` và `LEG` bằng `pKey`; kiểm tra leg mồ côi (`pKey=NA`), order không có fill và sự khớp giữa số lượng leg với vị thế. Khi so sánh tổng số dòng, phải xét khoảng thời gian `auditFrom`/`auditTo`.
6. Không kết luận log đầy đủ chỉ dựa trên số dòng đang hiển thị trong Pine Logs. Giữ output nguyên gốc đầy đủ; không bỏ META đầu, summary cuối hoặc cảnh báo trước khi lọc cho bước sau.
