# R1 • Kế hoạch triển khai nghiên cứu XAUUSD

**R1-DOCS-001 · 14/12/2026 · MASTER_PLAN_READY_FOR_TECH_LEAD_REVIEW**

Mục tiêu là xác định H1 hoặc H2 có lợi thế dương sau chi phí, tái lập được và đủ bền ngoài mẫu hay không. Nếu cả hai trượt, đóng nghiên cứu tự động R1. Việc bác bỏ sớm một giả thuyết bằng bằng chứng hợp lệ cũng hoàn thành mục tiêu nghiên cứu.

**Việc tiếp theo** là sửa pipeline theo R1-DATA-002-R1 rồi giao QA độc lập. Chưa thu thập toàn bộ lịch sử. [Danh mục giao việc](R1_TASK_BREAKDOWN.md) · [Thiết kế kỹ thuật](R1_SYSTEM_ARCHITECTURE.md) · [Sổ rủi ro](R1_RISK_REGISTER.md) · [Roadmap](R1_ROADMAP.md)

## Căn cứ và trạng thái

- **VERIFIED** tại `5f865740afe0746d26d5a3651750f440cb8eefac`, nhánh `research/r1-xauusd-quant-to-bot`. Đã đối chiếu HEAD local và origin trước khi lập gói. Chuỗi hồ sơ gồm đóng EMA `132e9b6`, khóa `b860898`, erratum F01–F03 `08ca64d`, inventory `d0c3cc6`, tooling `5f86574`. Tag ema920-closed có ở local, remote không trả ref khi kiểm tra.
- **VERIFIED** theo [Cổng 1](../gates/GD1_GATE_1.md) và [postmortem](../gates/GD1_POSTMORTEM.md). A/B/C lần lượt có 237/380/210 vị thế, PF 0,880/0,907/0,809, E −0,040/−0,037/−0,102R và mỗi preset chỉ 3/10 tháng dương. Tháng 11 thuận lợi trên mẫu ngắn. EMA CLOSED, giữ preset và baseline, không mở D hoặc biến thể.
- **VERIFIED** theo [inventory](../reviews/R1-DATA-001_DATA_QUALITY_REPORT.md) và kiểm tra offline. DATA_PARTIAL, calendar BLOCKED_DATA_AUTHORITY, exporter/validator REMEDIATION_REQUIRED. Sáu test exporter qua nhưng validator có thể báo READY sai trên mock, xem [bằng chứng](R1_RISK_REGISTER.md).
- **REPORTED** theo [acquisition](../reviews/R1-DATA-002_DATA_ACQUISITION_REPORT.md). Terminal từng có maxbars 100000, cache M1 thiếu và truy vấn tick lịch sử thất bại. **UNKNOWN** nguyên nhân lỗi tick, khả năng lấy đủ 18 tháng, lịch biết trước, biểu phí và contract năm 2025. Không suy từ maxbars hoặc thông số 2026.
- **PROPOSED** toàn bộ kiến trúc, task mới và cách phân pha dưới đây. DO-007 do PO cung cấp sau DO-006, chưa có bản trong Git tại checkpoint. Chỉ remediation được chỉ định. Không dùng báo cáo hoàn thành task làm bằng chứng gate PASS.

[Chương trình nguồn](authority/R1_SOURCE_PROGRAM_2026-12-03.md) và [quyết định](../DECISIONS.md) xác định quyền hạn. [Đặc tả](R1_PREREGISTRATION.md) sau DO-004 và [18 quyết định](R1_PREREG_DECISIONS.md) chi phối H1/H2. SHA-256 đặc tả `45f1b637866fd88531ba9ec6fdbbb14fff6b19c407a8cd451c82898ee6634687`. Giữ quy tắc bảo mật, Git và bằng chứng của [AGENTS](../../AGENTS.md). Logic Pine thuộc GĐ0/GĐ1. Đề nghị TL đồng bộ tham chiếu lịch sử trong AGENTS và [TASKS](../TASKS.md) ở task riêng, nhất là dependency engine sau Data Gate. Mọi mơ hồ ảnh hưởng kết quả trình DO trước DEV.

## Hai luồng độc lập

**A • Hỗ trợ giao dịch tay.** Giữ candidate local `611cc0e078fcfbd2d6f91ae3af130eddfeed233d`. Hồ sơ A-BUILD-001 báo 59/59 Python, compile và runtime chưa xác minh. Gate A chưa mở. PO compile Copilot và CopilotSelfTest, gửi build, hash, log riêng và kết quả self-test (kỳ vọng 125 ca, 0 lỗi), kiểm panel, lot, lịch local, journal và cảnh báo. Không phát tín hiệu entry. Panel lock chỉ có hiệu lực trong panel.

Theo A-SCOPE-DEC-001, floating PnL, daily guard theo equity, chuỗi thua, lịch tự động và báo cáo Telegram định kỳ nằm trong backlog. PO cần xử lý khác biệt risk mặc định 1% so với 0,5%, ngưỡng tiền cố định so với −2% equity và mâu thuẫn tự đóng lệnh với giới hạn chỉ cảnh báo/khóa. Chưa miễn phạm vi gốc. Trước Gate A, đối chiếu 10 ca lot, mọi lần kích hoạt bảo vệ, 100% deal và báo cáo trong hai tuần Demo theo phạm vi PO duyệt. A tiếp tục dù B dừng.

**B • Nghiên cứu định lượng.** H1 kiểm tra tiếp diễn khi phá biên Á lúc London mở cửa. H2 kiểm tra đảo chiều sau phá vỡ thất bại ở đỉnh/đáy ngày trước. Đây là cơ chế giả định. Mỗi giả thuyết có ledger, equity, quyết định và điều kiện dừng riêng. Không H3, không tối ưu, không thay baseline, không gộp trước khi hoàn tất FORWARD.

## Lộ trình và điều kiện chuyển pha

Mỗi dòng kế thừa vai trò, input, test, review, Git và điều kiện dừng trong [catalog](R1_TASK_BREAKDOWN.md). Đầu ra đã nghiệm thu của dependency là đầu vào bắt buộc. TL/DO cấp phép bằng văn bản từng bước, không ép deadline.

| Pha | Trạng thái và đầu vào | Công việc và bằng chứng để TL xét | Dừng khi |
|---|---|---|---|
| P00 | Chờ review hồ sơ | Kiểm branch, SHA, authority và phạm vi | Ref sai, nguồn đổi |
| P01 | Remediation theo DO-007 | Sửa F08–F16, regression, QA khác producer trên đúng SHA | Còn lỗi hoặc thiếu chứng cứ |
| P02 | Khóa sau P01 đến khi TL duyệt | PO và Data thu broker ticks, calendar, phí, spec, đối chiếu manifest | Không đủ nguồn thì báo blocker |
| P03 | Chưa mở, cần P02 | QA độc lập trình hồ sơ Data Gate | Thiếu một điều kiện bắt buộc |
| P04 | Chưa cấp phép, cần P03 PASS | Contracts, clock, closed bars, ATR, phiên và lịch | Sai DST, seed hoặc nhìn tương lai |
| P05 | Chưa mở, cần P04 | Fill tick/M1, sizing, chi phí và golden ledger | Lệch quote, R hoặc accounting |
| P06 | Chưa mở, cần P05 | Hai strategy, grid manifest, metrics và CLI | Khác spec, rò state |
| P07 | Chưa mở, cần P04–06 | QA độc lập, 40 ID, errata, replay, regression | Thiếu test hoặc finding trọng yếu |
| P08 | Chưa cấp phép, cần P07 | Chạy hai baseline DEV độc lập, khóa ledger | Invalid thì điều tra, trượt bắt buộc thì trình dừng |
| P09 | Chưa mở, cần P08 hợp lệ | Lưới đủ 18 ô gồm baseline, tính lại gate từ ledger | Trượt thì đóng giả thuyết |
| P10 | Chưa mở, cần DEV PASS tương ứng | EA baseline, PO compile, SET, SHA và audit | Sai build hoặc port |
| P11 | Chưa mở, cần P10 | Đối chiếu Python–EA và review độc lập | Không đạt hoặc mode không tương đương |
| P12 | Chưa cấp phép, cần parity PASS | Preflight, PO chạy HOLDOUT một lần, đối soát deal | Sự cố thì đóng băng bằng chứng, trượt thì dừng |
| P13 | Chưa mở, cần HOLDOUT PASS | Demo, journal, sự cố và đối chiếu theo tuần | Không đạt gate thì dừng |
| P14 | Chờ kết luận từng nhánh | Trình PO hồ sơ đủ điều kiện hoặc lập báo cáo đóng | Không tự triển khai production |

## Các cổng và phương pháp

**Data Readiness.** OANDA Global Markets Limited / OANDA_Global-Demo-1 / XAUUSD.sml. Thu [2024-07-01, 2026-01-01) UTC. Ưu tiên real ticks. Chỉ dùng broker M1 khi tick không đủ, DO chấp thuận và đủ chứng cứ chi phí. Không trộn mode, đổi broker hoặc mua dữ liệu.

QA đối chiếu [dataset](R1_DATA_MANIFEST.md), [calendar](R1_CALENDAR_MANIFEST.md), [cost](R1_COST_MODEL_MANIFEST.md) và [symbol](R1_SYMBOL_SPECIFICATION.md). Bắt buộc identity, bounds, timestamp basis, hash, row counts, integrity, coverage từng phiên/cửa sổ, ít nhất 100 D1 và 200 M15 hoàn chỉnh trước DEV, prevClose và ATR seed tái lập, lịch USD biết trước, commission/fee/swap, contract và spread theo mode. Chốt cửa sổ parity trước DEV. Chỉ TL nghiệm thu DATA_READY_REAL_TICKS hoặc DATA_READY_M1_FALLBACK. DATA_PARTIAL/DATA_BLOCKED giữ khóa engine.

**DEV [2025-01-01, 2026-01-01) UTC.** Mỗi kỳ bắt đầu flat 2.500 USD, risk 0,5% equity/vị thế. Warm-up không giao dịch. H1-G08 có láng giềng G02, G14, G11, G07, G09. H2-G09 có G03, G15, G07, G11, G10. Chạy theo đúng bảng §3, tuyệt đối không xếp hạng để đổi baseline. Đề xuất DO cho dừng sớm nếu baseline hợp lệ đã trượt một điều kiện bắt buộc, ghi grid NOT RUN. Không gọi baseline đạt riêng là DEV PASS.

| Gate | Điều kiện đồng thời sau chi phí |
|---|---|
| DEV | N ≥ 150, PF ≥ 1,30, E > +0,15R, ≥ 3/4 quý dương, ≥ 12/18 ô E > 0 và 5/5 láng giềng E > 0 |
| Parity | Recall ≥ 95%, precision ≥ 95%, ≥ 95% cặp ghép cùng đạt sai lệch Entry/SL/TP/Exit ≤ 1 tick và trị tuyệt đối ΔR ≤ 0,05R |
| HOLDOUT | N ≥ 150, PF ≥ 1,30, E > +0,15R, ≥ 6/11 tháng dương và E sau bỏ tháng tốt nhất > 0 |
| FORWARD | Paper Demo ≥ 56 ngày liên tục, E ≥ 50% E HOLDOUT của chính giả thuyết và không còn sự cố vận hành chưa xử lý |

**Parity.** Mặc định tháng 01–03/2025 UTC. Chỉ dịch sang cụm ba tháng liên tiếp kế tiếp nếu manifest trước DEV chứng minh thiếu coverage hoặc execution tương đương. Không chọn theo PnL. Nếu M1 không thể tạo parity tương đương, PARITY_BLOCKED_DATA_MODE.

**HOLDOUT [2026-01-01, 2026-11-28) UTC.** Chỉ PO chạy MT5 Strategy Tester Every tick based on real ticks. Trước khi chạy khóa RUN_ID, baseline, build, SET, phí, phiên, lịch 2026, warm-up, chất lượng tick và xác nhận chưa dùng lượt. Mỗi giả thuyết đủ điều kiện đúng một lượt, không thử một phần, không tự retry. Sự cố chuyển DO phân loại. Không dùng kết quả để chỉnh bất kỳ giả thuyết nào. Giá 2026 đã từng được quan sát ở EMA, không tuyên bố untouched toàn chương trình. Nếu M1, cô lập bảng spread tham chiếu đã duyệt khỏi dữ liệu hiệu suất.

**FORWARD và kết thúc.** Khóa cấu hình, thời điểm và từng ledger. Đối soát hằng tuần mất quote, restart, calendar, lệnh trùng và chi phí. Không thay chiến lược. Nếu cả hai trượt bất kỳ gate nghiên cứu hợp lệ nào, R1_AUTOMATED_RESEARCH_CLOSED. Nếu thiếu dữ liệu, giữ blocker. Nếu có nhánh vượt FORWARD, trình PO build, bằng chứng các gate, drawdown, giới hạn mẫu và incident history. Vốn thật, chi phí, visibility và merge main thuộc PO.

## Thống kê và kiểm định

- Tính theo vị thế. E = mean(Net_R), PF = tổng Net_USD dương chia trị tuyệt đối tổng Net_USD âm. Winrate = số Net_R > 0 chia N, kèm Wilson 95%. Báo trung bình thắng, trung bình thua và tỷ số thắng trung bình trên trị tuyệt đối thua trung bình theo R. Không suy payoff từ TP.
- Đo drawdown từ đỉnh trên cumulative R và equity USD/% gồm mốc ban đầu. Tách closed-position và mark-to-market nếu đủ dữ liệu. Báo tần suất, thời gian có vị thế trên thời gian phiên quan sát, thành phần chi phí, số skip và ambiguity theo kỳ.
- Cohort theo signal UTC (H1 LO, H2 close M15). Kỳ dương khi tổng Net_R > 0, rỗng không dương. Best month theo tổng Net_R, hòa xét tổng Net_USD rồi tháng sớm hơn. Loại cohort khỏi ledger hiện tại, không sizing lại.
- Không làm tròn khi xét ngưỡng. Zero trade có E/PF không xác định, không đếm dương. Có lãi không lỗ thì PF = +Infinity. R=NA hay thiếu dữ liệu làm run INVALID_FOR_GATE.
- Báo phân bố E, PF, N và DD cả lưới. Mẫu hữu hạn, phụ thuộc chuỗi, regime và feed CFD giới hạn suy rộng. P2 tùy DO duyệt trước DEV gồm block bootstrap ngày/tuần với seed và protocol khóa trước, CI của E, chuỗi thua và độ nhạy execution. Chỉ dùng chẩn đoán DEV, không thêm gate hoặc tối ưu. Tham khảo [Bailey và cộng sự](https://ssrn.com/abstract=2308659).

**Hoàn thành** khi từng kết luận có input hash, commit, ledger đối soát, test tái lập, QA độc lập và quyết định TL trong docs/gates/. Mọi thay đổi EA phải đối chiếu lại. Thiếu thẩm quyền thì dừng tại checkpoint, không tự nâng trạng thái.
