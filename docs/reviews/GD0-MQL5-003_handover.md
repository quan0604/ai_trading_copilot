# Báo cáo bàn giao — GD0-MQL5-003 Final Preflight R3

- **Task ID:** GD0-MQL5-003
- **Status:** READY FOR REVIEW — compile trên máy PO và đồng bộ trạng thái Pine/EA vẫn chưa được xác minh.
- **Workspace:** worktree `gd0-mql5-parity`; branch `feature/gd0-mql5-parity`.
- **Git remote:** `origin` = `https://github.com/quan0604/ai_trading_copilot.git`.
- **Review HEAD nhận:** `f62335dcff4b37f6df8ed294125c03fc01ee790d`.
- **HEAD sau thay đổi:** báo trong phản hồi sau commit; không nhúng SHA của commit vào chính commit.
- **PR:** #2, vẫn draft; không merge, không đổi trạng thái PR, không bật Auto-fix/auto-merge.
- **Broker:** PENDING theo GD0-DEC-001. Không chọn broker.
- **Giới hạn giữ nguyên:** PAPER-only, Strategy Tester-only, M5-only; không đặt lệnh; không chạy backtest dài hạn 01–10/2026.

## 1. Kết quả theo Acceptance

| Tiêu chí | Kết quả | Bằng chứng / giới hạn |
|---|---|---|
| A — Audit log giữ đủ độ chính xác giá TradingView | PASS theo đọc code | `P2S()` dùng số chữ số lớn hơn giữa `_Digits` và số chữ số cần cho `InpTVTickSize`, tối đa 16. Chỉ đổi định dạng string; giữ nguyên `Norm`, `RoundTick`, `FloorTick`, `CeilTick`, `StopRound`, `TargetRound`. Thêm `price_log_digits` trong META. Compile PO chưa xác nhận. |
| B — Trạng thái warmup, cross, position, equity | PASS về tài liệu/log; đồng bộ thực tế UNVERIFIED | META được ghi sau replay và bổ sung trạng thái cross trong cửa sổ nhận được. EA vẫn `REPLAY_NO_ENTRY`, nên mở đầu FLAT/vốn ban đầu không đại diện state Pine. Phương pháp và blocker ở mục 3. |
| C — Template chạy A/B | PASS, template có sentinel | Tạo `.set` A/B. `InpTVTickSize`, `InpTVQtyStep`, `InpTVPointValue`, `InpTVFxRate` để `0.0` có chủ đích; PO phải lấy từ Pine META. `InpServerTZ=2` và `InpServerGMT=99` là sentinel chưa xác nhận; EA từ chối chạy đến khi PO chọn múi giờ thật. Hai preset JSON không đổi. |
| Feed/tick inspection read-only | PASS về thiết kế; compile/chạy PO chưa xác nhận | Script không dùng API lệnh/vị thế. Xuất symbol spec, OHLC M5, tick count, coverage theo ngày, gaps cần rà soát. Chỉ gọi `CopyRates`/`CopyTicksRange` khi timezone đã xác nhận và terminal offline, để chỉ đọc local cache, tránh MT5 đồng bộ lịch sử quá phạm vi. |
| Compile 0 error, 0 warning | NOT VERIFIED — PO thực hiện | `AGENTS.md` giao compile MQL5 cho PO trên máy PO. Không chạy MetaEditor/MT5 trong task này. Cần nhận `Result: 0 errors, 0 warnings` cho cả EA và script trước khi nghiệm thu compile. |
| Baseline và preset không đổi | PASS theo SHA-256 | Cả 3 hash khớp `baseline/SHA256SUMS.txt` (xem mục 6). |
| Changelog riêng | PASS | Đã thêm mục `[GD0-MQL5-003]` vào `CHANGELOG.md`, gồm lý do và hash trước/sau của các file sản phẩm. |
| Push vào PR #2 hiện tại | Chờ thao tác cuối | Sẽ push fast-forward lên `feature/gd0-mql5-parity` sau kiểm tra status, `git add --dry-run -A` và xác nhận remote HEAD. Không force push. |

## 2. File thay đổi

| File | Thay đổi |
|---|---|
| `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` | Định dạng giá P2S theo độ chính xác tick; META trạng thái cross sau replay; sentinel/guard cho múi giờ server chưa xác nhận. Giữ nguyên `MinIdx` và logic làm tròn chiến lược. |
| `docs/contracts/mt5_audit_v11.md` | Làm rõ độ chính xác giá, META state mới, ngữ nghĩa warmup/state và giới hạn đồng bộ. Không đổi CSV header. |
| `configs/mt5/GD0-MQL5-003_V31-A_template.set` | Template PAPER/Tester/M5 cho preset A; giá trị TV và timezone chưa biết được đánh dấu bằng sentinel. |
| `configs/mt5/GD0-MQL5-003_V31-B_template.set` | Template PAPER/Tester/M5 cho preset B; giá trị TV và timezone chưa biết được đánh dấu bằng sentinel. |
| `src/mql5/scripts/GD0_Feed_Inspector.mq5` | Công cụ đọc symbol spec, M5 OHLC và tick history theo phạm vi cố định 01/01–27/11/2026. |
| `CHANGELOG.md` | Changelog riêng cho GD0-MQL5-003. |
| `docs/reviews/GD0-MQL5-003_handover.md` | Báo cáo này. Hash sau của chính báo cáo không nhúng trong nội dung; được trả trong phản hồi để tránh tự tham chiếu. |

## 3. Trạng thái đầu kỳ và phương án đồng bộ

### Warmup và indicator

- EA chờ đủ `InpCalcBars` nến đóng (mặc định template 1.500), sau đó replay cửa sổ được MT5 trả về.
- EMA/ATR được tính trên cửa sổ này; META ghi số bar, thời điểm đầu/cuối, `MinIdx` và cận dư seed EMA.
- Dữ liệu đầu vào TradingView và MT5 có thể khác feed hoặc anchor. `MinIdx` giữ nguyên theo quyết định Leader; readiness parity chưa được kiểm chứng.

### Cross state

- Replay gọi `UpdateCrossAt()` trên cửa sổ hiện có. META sau replay ghi cross lên/xuống gần nhất, tuổi bar, `PrevX` và cờ `used`.
- Đây là state dựng từ cửa sổ MT5 hiện có, chưa chứng minh trùng Pine.

### Position và equity state

- Entry bị tắt trong warmup (`REPLAY_NO_ENTRY`); do đó EA vào giai đoạn ghi đối chiếu với `FLAT` và equity bằng vốn ban đầu.
- Pine có thể đang giữ vị thế hoặc có equity khác tại đúng timestamp đó. EA hiện không nhận state seed và không replay lệnh lịch sử trước cửa sổ warmup.
- Vì vậy **chưa thể tuyên bố state đầu kỳ đã đồng bộ**.

### Phương pháp tái lập

1. PO chọn một UTC anchor trước giai đoạn so sánh, cố định symbol/feed, timezone, A/B và vốn khởi đầu.
2. PO cung cấp Pine `AUDIT2`/trades và MT5 bars/ticks bao phủ từ anchor; trước hết đối chiếu OHLC và timestamp.
3. Để đồng bộ position/equity, cần replay PAPER từ anchor với entry hoạt động trước thời điểm đối chiếu. EA R3 hiện chưa có chế độ đó; cần Tech Lead giao riêng sau khi xác nhận dữ liệu thật. Không nhập tay equity/vị thế suy ra từ tổng trade nếu còn leg/vị thế mở.
4. Nếu không có đủ history chung hoặc feed khác nhau, báo blocker parity; phân loại gaps theo feed/session trước khi thay đổi code. Pine và preset không sửa.

## 4. Template A/B và việc PO cần cung cấp

Hai file `.set` đặt `InpPreset=1` (A) hoặc `2` (B), `InpMode=0` (PAPER), `InpCalcBars=1500`, CSV và candidate logging bật.

PO cần nhập trước khi chạy:

1. `InpTVTickSize`, `InpTVQtyStep`, `InpTVPointValue`, `InpTVFxRate` từ dòng META của đúng symbol/feed trên TradingView. Giá trị `0.0` trong template chỉ là sentinel chưa có dữ liệu; EA sẽ từ chối chạy.
2. `InpServerTZ`: chọn NY-close chỉ khi broker xác nhận UTC+2/UTC+3 theo DST Mỹ; nếu khác, chọn FIXED và nhập `InpServerGMT` bằng offset UTC thực tế. Mặc định `2` / `99` là sentinel chưa chọn, không phải giá trị broker.
3. Giữ `InpLogCSV=true`, `InpLogCandidates=true`; để `InpRunId` trống để EA tự sinh ID khác nhau cho từng lần chạy.
4. Chạy trong Strategy Tester, M5, PAPER. Không dùng chế độ Auto/real.

## 5. Feed Inspector và giới hạn tải dữ liệu

Script: `src/mql5/scripts/GD0_Feed_Inspector.mq5`.

- Chỉ đọc thông số symbol và history; không gọi API đặt/sửa/đóng lệnh.
- Phạm vi cố định: UTC `[2026-01-01 00:00:00, 2026-11-28 00:00:00)`, gồm đến hết ngày 27/11/2026.
- Xuất 4 CSV trong `Common\Files`: `GD0_FEED_<symbol>_<RUN_ID>_SPEC.csv`, `_M5.csv`, `_TICK_CHECK.csv`, `_TICK_GAPS.csv`. Tên symbol được làm sạch ký tự phân cách; CSV không được commit lên repo.
- Script chỉ gọi `CopyRates` và `CopyTicksRange` nếu terminal **offline** và múi giờ đã được PO xác nhận. Khi đang kết nối, script ghi status “skipped” và không đọc history; thao tác này tránh MQL5 tự đồng bộ dữ liệu. `CopyTicksRange` có biên thời gian bao gồm cả hai đầu; truy vấn từng ngày dùng cuối ngày trừ 1 ms để không chạm ngày kế tiếp. Tham khảo [MQL5 CopyTicksRange](https://www.mql5.com/en/docs/series/copyticksrange) và [MQL5 xử lý tick history](https://www.mql5.com/en/book/applications/timeseries/timeseries_ticks_mqltick).
- Thời điểm server trong giờ DST mùa thu bị lặp sẽ được đánh dấu `DST_AMBIGUOUS`, không đoán UTC.
- Mỗi ngày không có tick được ghi `NO_TICKS_REVIEW`; gaps vượt ngưỡng cấu hình (mặc định 60 phút, chỉ là ngưỡng điều tra) được ghi `INVESTIGATE_NOT_MISSING_VERDICT`. Không phân loại khoảng đóng cửa, nghỉ lễ hay thiếu dữ liệu nếu chưa có lịch quote của broker.
- Nếu local cache thiếu history, tool chỉ báo lỗi/số liệu hiện có. Không bật kết nối hoặc tải bổ sung trong phạm vi task này; mọi bước tải thêm cần PO xác nhận phạm vi.

## 6. Hash và baseline

### Baseline/preset trước và sau

| File | SHA-256 | Kết quả |
|---|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` | Không đổi; khớp `baseline/SHA256SUMS.txt` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` | Không đổi; khớp `baseline/SHA256SUMS.txt` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` | Không đổi; khớp `baseline/SHA256SUMS.txt` |

### File GD0-MQL5-003

Hash của `CHANGELOG.md` và báo cáo này không được nhúng vào chính các file đó; hai hash tự tham chiếu sẽ được báo trong phản hồi bàn giao.

| File | SHA-256 trước | SHA-256 sau |
|---|---|---|
| `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` | `56e0fe7ce7e74f8769c8fbdece6873ea61883cc5a13fd842d06fcd51be03a780` | `752a1eeacef885da3ca8ca8a40dffbd1ce8edf8a83758cd6176657b52416ba87` |
| `docs/contracts/mt5_audit_v11.md` | `efcc9342df317c41a705251c3a6589342844df4b2fd18330d81384ea0db86f8e` | `f539f039642fdd327ea74a7a3a2d3ce4a7f99266bb44939f3c7e158015c9d158` |
| `configs/mt5/GD0-MQL5-003_V31-A_template.set` | — | `43bdd90bc2013432f8e9a3eaca6304c86e1fad1ea6406c6821416f626175bf16` |
| `configs/mt5/GD0-MQL5-003_V31-B_template.set` | — | `bedfadfdd67c9143334446855d9f63199b67aea6e9822be7dfdd4ea8089a5e98` |
| `src/mql5/scripts/GD0_Feed_Inspector.mq5` | — | `0d07e6357a9f6f0fa3c68711ede3922d1543a27295db7c7fc2b23f2a13b80d34` |
| `CHANGELOG.md` | `37463b4cd402ad53a68d7ac34fc1d71790afe694df3a8cfb8dee2fd46215f066` | reported in final reply (self-hash not embedded) |
| `docs/reviews/GD0-MQL5-003_handover.md` | — | reported in final reply (self-hash not embedded) |

## 7. Checklist PO thao tác

1. Mở MetaEditor trên máy PO. Compile `src/mql5/EMA920_Pro_v31_Bot_v1.1.mq5` và `src/mql5/scripts/GD0_Feed_Inspector.mq5`; gửi lại dòng `Result:` riêng cho từng file và phiên bản MetaEditor. Kỳ vọng mỗi file `0 errors, 0 warnings`.
2. Gửi dòng Pine `AUDIT2,META` cho đúng feed/symbol để điền bốn `InpTV*` trong `.set` A/B.
3. Cung cấp tên broker/symbol và timezone server thực tế (fixed offset hay NY-close/DST); chưa cần chọn/đổi broker theo chỉ dẫn của agent.
4. Chạy EA chỉ trong Strategy Tester, M5, PAPER, sau khi các sentinel đã thay bằng thông tin thật. Gửi lại tên file log theo `CONFIG_ID`, `RUN_ID`, dòng Summary và các giá trị TV/timezone đã nhập. Không tải CSV thô lên repo.
5. Nếu muốn dùng Feed Inspector, xác nhận timezone, chạy khi MT5 offline để chỉ đọc local cache; gửi lại tên 4 CSV và phần Summary/gap cần rà soát. Nếu history thiếu, dừng ở báo cáo cache hiện có và hỏi PO trước khi sync/tải thêm.

## 8. Changelog GD0-MQL5-003

- `P2S()` hiển thị giá với độ chính xác tối thiểu cần từ symbol MT5 và tick TradingView; không sửa chiến lược rounding.
- META state được ghi sau warmup replay để thấy cross state dựng lại; ghi rõ position/equity của EA không đại diện trạng thái Pine.
- Thêm server-timezone sentinel để tránh dùng ngầm broker/timezone chưa xác nhận.
- Tạo hai `.set` A/B và script Feed Inspector read-only theo phạm vi cố định, offline-cache-only.
- Cập nhật contract; giữ nguyên CSV header, `MinIdx`, Pine và preset.

## 9. Kết luận và bước tiếp theo

Code/tài liệu sẵn sàng Tech Lead review. Chưa thể đóng Acceptance compile cho tới khi PO trả log compile; parity/state synchronization cũng chưa được kiểm chứng. Task dừng tại READY FOR REVIEW. Không merge, không force push, không chạy backtest dài hạn.
