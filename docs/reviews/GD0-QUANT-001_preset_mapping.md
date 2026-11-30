# GD0-QUANT-001 — Mapping preset Pine v3.1.1

Nguồn giá trị: `configs/02_CONFIG_PRESETS.json` tại base commit `4765926ff2b42bf54473a3d1406a2b969ca8b582`. Đây là mapping đầy đủ các trường cài đặt A/B sang Pine v3.1.1; giá trị JSON được so sánh theo kiểu dữ liệu, không dựa trên khác biệt định dạng số như `1` và `1.0`.

## Định danh và phạm vi

| Chọn Preset | `CONFIG_ID` | Nguồn giá trị hiệu lực |
|---|---|---|
| Custom | `CUSTOM` | Các input Pine gốc; mặc định và ràng buộc input giữ như v3.1 |
| A | `V31-A-20261127` | Toàn bộ 59 trường dưới đây từ `presets.A` |
| B | `V31-B-20261130` | Toàn bộ 59 trường dưới đây từ `presets.B` |

Trong A/B, các trường cài đặt giao dịch không có trong JSON giữ mặc định v3.1. Chín input research không có trong JSON nhưng có thể ảnh hưởng hành vi được khóa về mặc định gốc cho A/B: `rPivot=3`, `rAge=60`, `rSlopeN=3`, `rSlopeMin=0.0`, `rTrendN=10`, `rBodyMin=0.25`, `rCloseMin=0.65`, `rCooldown=20`, `rReLookback=10`. Chọn Custom thì chúng trở lại input gốc có thể chỉnh sửa. Input chỉ dành cho chart/log giữ nguyên định nghĩa và mặc định gốc.

### Kiểm soát input ngoài JSON

Đã rà soát đủ 24 input gốc không có trong JSON:

- **9 input research được khóa về default v3.1 khi A/B** như danh sách trên; giá trị UI dạng `...Custom` không thể làm đổi phép tính A/B.
- **15 input còn lại chỉ điều khiển log/chart/alert** và không được dùng trong điều kiện tạo/sửa lệnh: `auditLog`, `auditFrom`, `auditTo`, `rLog`, `showZones`, `showEMAs`, `showTrendEMA`, `showTradeLevels`, `showSignalMarks`, `showEarlyPreview`, `enablePreviewAlerts`, `showRejectedMarks`, `showPlanLabels`, `keepPlanLabels`, `showLivePanel`. Trong số này `auditLog`, `auditFrom`, `auditTo`, `rLog` có thể làm log thiếu/khác phạm vi nhưng không đổi tín hiệu.

Vì vậy, trong 83 input gốc của Pine v3.1, 59 trường cấu hình lấy từ JSON, 9 trường strategy ngoài JSON bị cố định về default cho A/B, và 15 input log/hiển thị chỉ tác động đầu ra phụ. Pine v3.1.1 thêm đúng một input chọn Preset, tổng cộng 84 input; Custom vẫn dùng 83 input gốc.

## Mapping toàn bộ trường JSON

Cột “Input Pine” là biến hiệu lực được logic Pine v3.1 dùng. Cột “Input Custom” là input UI giữ giá trị mặc định gốc; chỉ dùng khi chọn Custom.

| Trường JSON | Input Pine | Input Custom | A | B |
|---|---|---|---:|---:|
| `presets.A.signal.fastLen` / `presets.B.signal.fastLen` | `fastLen` | `fastLenCustom` | `9` | `9` |
| `presets.A.signal.slowLen` / `presets.B.signal.slowLen` | `slowLen` | `slowLenCustom` | `20` | `20` |
| `presets.A.signal.sigWindow` / `presets.B.signal.sigWindow` | `sigWindow` | `sigWindowCustom` | `3` | `3` |
| `presets.A.signal.needBeyond` / `presets.B.signal.needBeyond` | `needBeyond` | `needBeyondCustom` | `false` | `false` |
| `presets.A.signal.allowLong` / `presets.B.signal.allowLong` | `allowLong` | `allowLongCustom` | `true` | `true` |
| `presets.A.signal.allowShort` / `presets.B.signal.allowShort` | `allowShort` | `allowShortCustom` | `true` | `true` |
| `presets.A.signal.exitOnOpp` / `presets.B.signal.exitOnOpp` | `exitOnOpp` | `exitOnOppCustom` | `false` | `false` |
| `presets.A.risk.riskPct` / `presets.B.risk.riskPct` | `riskPct` | `riskPctCustom` | `0.75` | `0.8` |
| `presets.A.risk.compound` / `presets.B.risk.compound` | `compound` | `compoundCustom` | `true` | `true` |
| `presets.A.risk.qtyStepIn` / `presets.B.risk.qtyStepIn` | `qtyStepIn` | `qtyStepInCustom` | `0` | `0` |
| `presets.A.risk.modelSlipTicks` / `presets.B.risk.modelSlipTicks` | `modelSlipTicks` | `modelSlipTicksCustom` | `5` | `5` |
| `presets.A.risk.feeReserve` / `presets.B.risk.feeReserve` | `feeReserve` | `feeReserveCustom` | `0` | `0` |
| `presets.A.risk.extraStopPx` / `presets.B.risk.extraStopPx` | `extraStopPx` | `extraStopPxCustom` | `0` | `0` |
| `presets.A.stop_loss.swingStr` / `presets.B.stop_loss.swingStr` | `swingStr` | `swingStrCustom` | `2` | `2` |
| `presets.A.stop_loss.slLookback` / `presets.B.stop_loss.slLookback` | `slLookback` | `slLookbackCustom` | `15` | `20` |
| `presets.A.stop_loss.slBufATR` / `presets.B.stop_loss.slBufATR` | `slBufATR` | `slBufATRCustom` | `0.1` | `0.1` |
| `presets.A.stop_loss.minSLATR` / `presets.B.stop_loss.minSLATR` | `minSLATR` | `minSLATRCustom` | `0.5` | `0.5` |
| `presets.A.stop_loss.maxSLATR` / `presets.B.stop_loss.maxSLATR` | `maxSLATR` | `maxSLATRCustom` | `2.5` | `2.5` |
| `presets.A.stop_loss.atrLen` / `presets.B.stop_loss.atrLen` | `atrLen` | `atrLenCustom` | `14` | `14` |
| `presets.A.filters.useADX` / `presets.B.filters.useADX` | `useADX` | `useADXCustom` | `false` | `false` |
| `presets.A.filters.adxMin` / `presets.B.filters.adxMin` | `adxMin` | `adxMinCustom` | `20` | `20` |
| `presets.A.filters.adxLen` / `presets.B.filters.adxLen` | `adxLen` | `adxLenCustom` | `14` | `14` |
| `presets.A.filters.useChop` / `presets.B.filters.useChop` | `useChop` | `useChopCustom` | `true` | `true` |
| `presets.A.filters.chopMax` / `presets.B.filters.chopMax` | `chopMax` | `chopMaxCustom` | `55` | `55` |
| `presets.A.filters.chopLen` / `presets.B.filters.chopLen` | `chopLen` | `chopLenCustom` | `14` | `14` |
| `presets.A.filters.useWhip` / `presets.B.filters.useWhip` | `useWhip` | `useWhipCustom` | `true` | `true` |
| `presets.A.filters.maxPrevX` / `presets.B.filters.maxPrevX` | `maxPrevX` | `maxPrevXCustom` | `1` | `1` |
| `presets.A.filters.whipLen` / `presets.B.filters.whipLen` | `whipLen` | `whipLenCustom` | `20` | `20` |
| `presets.A.filters.useSep` / `presets.B.filters.useSep` | `useSep` | `useSepCustom` | `true` | `true` |
| `presets.A.filters.sepMin` / `presets.B.filters.sepMin` | `sepMin` | `sepMinCustom` | `0.05` | `0.05` |
| `presets.A.filters.useTrend` / `presets.B.filters.useTrend` | `useTrend` | `useTrendCustom` | `true` | `false` |
| `presets.A.filters.trendLen` / `presets.B.filters.trendLen` | `trendLen` | `trendLenCustom` | `200` | `200` |
| `presets.A.filters.useHTF` / `presets.B.filters.useHTF` | `useHTF` | `useHTFCustom` | `false` | `false` |
| `presets.A.filters.htfTF` / `presets.B.filters.htfTF` | `htfTF` | `htfTFCustom` | `240` | `240` |
| `presets.A.filters.htfLen` / `presets.B.filters.htfLen` | `htfLen` | `htfLenCustom` | `50` | `50` |
| `presets.A.filters.useSess` / `presets.B.filters.useSess` | `useSess` | `useSessCustom` | `true` | `true` |
| `presets.A.filters.sessStr` / `presets.B.filters.sessStr` | `sessStr` | `sessStrCustom` | `0600-2330` | `0600-0000` |
| `presets.A.filters.sessTZ` / `presets.B.filters.sessTZ` | `sessTZ` | `sessTZCustom` | `Asia/Ho_Chi_Minh` | `Asia/Ho_Chi_Minh` |
| `presets.A.sr.useRoom` / `presets.B.sr.useRoom` | `useRoom` | `useRoomCustom` | `false` | `false` |
| `presets.A.sr.minRoomR` / `presets.B.sr.minRoomR` | `minRoomR` | `minRoomRCustom` | `0.8` | `0.8` |
| `presets.A.sr.pivLen` / `presets.B.sr.pivLen` | `pivLen` | `pivLenCustom` | `10` | `10` |
| `presets.A.sr.zoneAge` / `presets.B.sr.zoneAge` | `zoneAge` | `zoneAgeCustom` | `150` | `150` |
| `presets.A.sr.usePDHL` / `presets.B.sr.usePDHL` | `usePDHL` | `usePDHLCustom` | `true` | `true` |
| `presets.A.management.tp1R` / `presets.B.management.tp1R` | `tp1R` | `tp1RCustom` | `1` | `1` |
| `presets.A.management.tp1Pct` / `presets.B.management.tp1Pct` | `tp1Pct` | `tp1PctCustom` | `50` | `50` |
| `presets.A.management.beOffR` / `presets.B.management.beOffR` | `beOffR` | `beOffRCustom` | `0.05` | `0.05` |
| `presets.A.management.trailMode` / `presets.B.management.trailMode` | `trailMode` | `trailModeCustom` | `R-Step` | `R-Step` |
| `presets.A.management.trailSwN` / `presets.B.management.trailSwN` | `trailSwN` | `trailSwNCustom` | `5` | `5` |
| `presets.A.management.trailATRm` / `presets.B.management.trailATRm` | `trailATRm` | `trailATRmCustom` | `2` | `2` |
| `presets.A.management.runMode` / `presets.B.management.runMode` | `runMode` | `runModeCustom` | `Vùng cản kế tiếp` | `Vùng cản kế tiếp` |
| `presets.A.management.runR` / `presets.B.management.runR` | `runR` | `runRCustom` | `3` | `3` |
| `presets.A.p1_research.rStructure` / `presets.B.p1_research.rStructure` | `rStructure` | `rStructureCustom` | `OFF` | `OFF` |
| `presets.A.p1_research.rSlopeMode` / `presets.B.p1_research.rSlopeMode` | `rSlopeMode` | `rSlopeModeCustom` | `OFF` | `OFF` |
| `presets.A.p1_research.rUseTrendSlope` / `presets.B.p1_research.rUseTrendSlope` | `rUseTrendSlope` | `rUseTrendSlopeCustom` | `false` | `false` |
| `presets.A.p1_research.rUseExt` / `presets.B.p1_research.rUseExt` | `rUseExt` | `rUseExtCustom` | `false` | `true` |
| `presets.A.p1_research.rExtMax` / `presets.B.p1_research.rExtMax` | `rExtMax` | `rExtMaxCustom` | `0.75` | `0.75` |
| `presets.A.p1_research.rUseMom` / `presets.B.p1_research.rUseMom` | `rUseMom` | `rUseMomCustom` | `false` | `false` |
| `presets.A.p1_research.rUseDI` / `presets.B.p1_research.rUseDI` | `rUseDI` | `rUseDICustom` | `false` | `false` |
| `presets.A.p1_research.rReMode` / `presets.B.p1_research.rReMode` | `rReMode` | `rReModeCustom` | `OFF` | `OFF` |

## Strategy Properties

Các trường này nằm trong khai báo `strategy()` và giống nhau với A, B, Custom; Pine không cho lựa chọn Preset thay đổi thuộc tính strategy sau khi biên dịch.

| Trường JSON | Khai báo Pine | Giá trị |
|---|---|---:|
| `strategy_properties.initial_capital_usd` | `initial_capital` | `2500` |
| `strategy_properties.pyramiding` | `pyramiding` | `0` |
| `strategy_properties.process_orders_on_close` | `process_orders_on_close` | `true` |
| `strategy_properties.slippage_ticks` | `slippage` | `5` |
| `strategy_properties.commission` | `commission_type = strategy.commission.cash_per_contract`; `commission_value` | `0.0` |
| `strategy_properties.calc_on_every_tick` | `calc_on_every_tick` | `true` |
| `strategy_properties.use_bar_magnifier` | `use_bar_magnifier` | `false` |

`default_qty_type`, `default_qty_value`, `calc_on_order_fills`, margin, và các strategy properties không có trong JSON giữ nguyên như baseline Pine v3.1.

## JSON không phải input giao dịch

- `symbol=XAUUSD`, `timeframe=M5`: điều kiện chọn chart cho PO; Pine tiếp tục đọc `syminfo.tickerid` và `timeframe.period`, không ép symbol/timeframe bằng input.
- `presets.A/B.config_id`: đưa vào cuối dòng `AUDIT2,META`; đồng thời nối cuối dòng `AUDIT2,POSITION` để định danh vị thế.
- `captured`, `tradingview_result`, `diff_vs_A` và `_note`: metadata/tài liệu, không phải input Pine.

## Kiểm tra mapping

Kiểm tra tĩnh đối chiếu 59 literal hiệu lực A/B trong file Pine với 59 giá trị mỗi preset trong JSON; đồng thời kiểm tra kiểu `bool`, `int`, `float`, `string` so với kiểu khai báo input Pine. Custom so sánh mặc định, kiểu input, giới hạn và tùy chọn với khai báo baseline. Kết quả/giới hạn compile ghi trong [handover](GD0-QUANT-001_handover.md); compile thực tế TradingView hiện là `UNVERIFIED`.

Tham khảo kiểu qualifier Pine v6: [TradingView Pine Script User Manual — Type system](https://www.tradingview.com/pine-script-docs/language/type-system/) và [Inputs](https://www.tradingview.com/pine-script-docs/concepts/inputs/).
