# Danh sách công việc AI Trading Copilot

Đây là danh sách trạng thái duy nhất. Làm theo mức ưu tiên và phụ thuộc. Chủ trì ghi trạng thái khi bằng chứng thay đổi. Trao đổi với PO khi cần thao tác, quyết định hoặc duyệt Báo cáo cổng. [Quyết định và căn cứ](DECISIONS.md)

## GĐ0 — Parity A/B/C và độ phủ dữ liệu

Pine v3.1 là nguồn sự thật. Ba preset đóng băng là A = V31-A-20261127, B = V31-B-20261130, C = V31-C-20261202. C kế thừa B, bật lọc xu hướng H4 và dùng EMA200. Cửa sổ parity chung là 02–27/11/2026 giờ VN. Cửa sổ kiểm dữ liệu tick là 01/01–27/11/2026. [Bằng chứng và mẫu Báo cáo cổng](gates/GD0_GATE_0.md)

| Mã | Ưu tiên và chủ trì | Trạng thái | Phụ thuộc hoặc tiêu chí đóng |
|---|---|---|---|
| R0 | Tech Lead | Xong | Đã kiểm kê baseline, preset, ba PR và bằng chứng. |
| R1 | Ưu tiên 1 · PO + MQL5 | Đã chạy A/B PAPER | Đủ hai bộ CSV, 41/41 quote ENTRY hợp lệ. Spread tại deal đo ở GĐ1. |
| R2 | Ưu tiên 1 · PO + Quant | Đã nghiệm thu trong phạm vi audit Cổng 0 | Hai log mới khớp 17/17 vị thế và 34/34 LEG. BUY 27/11 có ở cả hai bản, chênh SL/TP1 một tick không tái diễn. Có 17 CANDIDATE cùng REJECT khác nhãn SESSION ngoài phiên. [Review R2](reviews/GD0-R2-DATA-RUN_review.md) |
| R14 | PO + Quant | Đã xác minh Pine Logs CORE | META đúng C, 16 vị thế và 32 LEG, parser 0 lỗi. Đủ đầu vào TradingView cho R13. [Review R14](reviews/GD0-R14-TVC_review.md) |
| R3 | Quant + Data | Đã giải thích M01/M02 cho tập replay A/B | Kiểm từ export TradingView gốc, AUDIT2 và MT5 Inspector. M01 `bar_index=48` dưới ngưỡng `ready`. M02 đổi nhánh Separation khi bỏ nến 06:05 VN khỏi chuỗi M5 Pine. Giữ source Diagnostic dự phòng nếu lượt mới cần tái hiện. [Bằng chứng](reviews/GD0_LEADER_TASKS_20261202_evidence.md) |
| R4 | MQL5 | Chưa kích hoạt | Chỉ phát hành nếu R3 chứng minh lỗi port. Sửa theo Pine, ghi changelog và chạy đối chiếu lại. |
| R10 | Quant + MQL5 | Đang làm | JSON ABC, Pine C và SET C local đã chuẩn bị. Pine đã kiểm tra tĩnh 59 input mỗi preset. Chờ compile Pine qua R14 và kiểm SET C với EA R11 trong Tester. |
| R11 | MQL5 + PO | QA retest đạt cho compile | Đã khóa SHA qua retest F8, bằng chứng QA tại commit local `17511c3`. Chờ PO compile, xác nhận timezone C và dữ liệu R12 trước Tester. SET C để UNSET. Cần bằng chứng R12 về biên/EMA H4 và hồi quy A/B trên ứng viên. [Bằng chứng kỹ thuật](reviews/GD0_R11_R13_local_evidence.md) |
| R12 | Data | Đã nghiệm thu đối chiếu dữ liệu H4 | 1.030/1.030 giờ mở và giờ đóng khớp, gồm 119 nến mở trong CORE. Kiểm nguồn H4 và warmup thực tế tiếp tục trong R13. [Review R12](reviews/GD0-R12_TechLead_review.md) |
| R13 | Data + MQL5 | CORE C đã chấm | Khớp 15/16, Recall và Precision 93,75%, 0 INVALID. Hai lệch trùng M01/M02. 0/45 mức vượt dung sai 0,170. [Review C](reviews/GD0-R13-C-PARITY_review.md) |
| R5 | Data + MQL5 | R5D PASS phần số đếm | 331/331 ngày khớp R5, err=0. Phần 4(c) ghi giả định đóng phiên Good Friday theo GD0-DEC-009. |
| R6 | Data | Đạt Tiêu chí 3 A/B | 39 vị thế khớp, 0/117 mức SL/TP vượt dung sai. Dung sai A 0,175 và B 0,170. |
| R7 | Tech Lead | PR #1 và #2 sẵn sàng duyệt push | PR #3 đã merge tại b4333944 và CI main xanh. PR #1 ứng viên 036192f, PR #2 ứng viên 4000810. Mỗi ứng viên đạt 117/117 test local. GitHub vẫn Draft trên HEAD cũ. PR #1 chứa Pine/JSON của C và PR #2 chứa EA/SET của C. Phạm vi công khai preset C còn cần PO xác nhận. |
| R8 | Tech Lead | Đã xử lý theo PO | Ruleset main active. HEAD PR #2 60130bc đã gỡ mã. Rà lịch sử PR #2 phát hiện 3 mã thư mục MT5 trong một tài liệu, không phát hiện dữ liệu giao dịch thật, token hay số tài khoản trong phạm vi quét. Giữ lịch sử và giữ trạng thái repo PUBLIC hiện hành. |
| R9 | Tech Lead rồi PO | Đã duyệt mở GĐ1 cho A/B/C | PO chấp nhận giả định lịch Good Friday theo GD0-DEC-009. [Quyết định GĐ1](DECISIONS.md#gd1-dec-001--po-duyệt-mở-gđ1-cho-abc) |

## Task thực thi Cổng 0 — 02/12/2026

Các mã dưới đây tách chủ trì và điều kiện kích hoạt của các mục R đã có. Agent 01 phụ trách Pine, Agent 02 phụ trách MQL5 và Agent 03 phụ trách dữ liệu. PO chạy nền tảng theo [checklist gộp R1/R2/R11/R12/R14/R5D](reviews/GD0_R1_R2_R14_PO_checklist.md). Tech Lead nghiệm thu từng đầu ra và cập nhật danh sách này.

| Mã | Chủ trì | Tiêu chí | Phụ thuộc | Trạng thái |
|---|---|:---:|---|---|
| GD0-R1-DATA-PREP | Agent 03 | 3 | Không | Đã nghiệm thu `fd75b0c` cho phần chuẩn bị. Khóa cửa sổ CORE và tái lập 39 cặp trên hồ sơ cũ. |
| GD0-R2-PINE-PREP | Agent 01 | 2, 3 | Không | Đã nghiệm thu rà tĩnh tại `5510de9`. Bảng trường và scope đã giao Agent 03. |
| GD0-R2-DATA-PREP | Agent 03 | 2, 3 | Không | Đã nghiệm thu `fd75b0c` cho phần chuẩn bị. Adapter phát hiện thiếu LEG và chênh một tick trên fixture. |
| GD0-R12-DATA-PREP | Agent 03 | 1, 2 | Không | Đã nghiệm thu phần chuẩn bị, 31/31 SYNTHETIC. Runtime phải kiểm riêng dòng TV trùng khóa và giờ đóng ở biên. |
| GD0-R13-DATA-PREP | Agent 03 | 1, 2, 3 | Không | Đã nghiệm thu parser/matcher 117/117 SYNTHETIC và hồi quy A/B. Runtime cần kiểm độc lập dấu close–EMA với lý do HTF. |
| GD0-R3-PINE-PREP | Agent 01 | 2 | Không | Đã nghiệm thu tĩnh tại `5510de9`. Ứng viên Diagnostic và checklist giữ dự phòng. Compile chỉ khi cần chạy. |
| GD0-R5D-MQL-PREP | Agent 02 | 4 | Không | Đã nghiệm thu phần chuẩn bị. Script và suite exact ref đã kiểm lại. Runtime cần kiểm metadata và retry của cửa sổ lễ. |
| GD0-R11-QUOTE-PREP | Agent 02 | 3 | Không | Đã nghiệm thu. F8 thiếu Bid/Ask và timestamp của tick xử lý ENTRY. Đã giao ứng viên bổ sung audit. |
| GD0-R11-C-QUOTE-AUDIT | Agent 02 | 3 | R11-QUOTE-PREP đã xác định thiếu quote ở F8 | Đã nghiệm thu chuẩn bị trên `e39bb2f`. Compile và Tester chờ PO theo điều kiện R11-C-TESTER. |
| GD0-R9-GATE-DRAFT | Tech Lead | 1–4 | Hồ sơ bằng chứng hiện có | Khung đã cập nhật. Kết luận cổng chờ dữ liệu và review từng tiêu chí. |
| GD0-R1-DATA-RUN | Agent 03 | 3 | R1-DATA-PREP và CSV runtime A/B | Đã nghiệm thu mức giá từ 2 lượt PAPER. Gộp mẫu cho dung sai 0,170 và giữ kết quả 0/117 vượt. Ảnh compile/Journal riêng chưa có. [Review R1](reviews/GD0-R1-DATA-RUN_review.md) |
| GD0-R2-DATA-RUN | Agent 03 | 1–3 | Hai Pine Logs A của PO | Đã nghiệm thu audit CORE. 17/17 vị thế và 34/34 LEG khớp. [Review R2](reviews/GD0-R2-DATA-RUN_review.md) |
| GD0-R2-PINE-RUN | Agent 01 | 2, 3 | Chênh một tick tái diễn trên hai log mới | Giữ dự phòng. Hai log mới có cùng SL/TP1 tại khóa mục tiêu. |
| GD0-R12-H4-RUN | Agent 03 | 1, 2 | Đã nhận log TV và CSV H4 MT5 | PASS đối chiếu chuỗi. Khớp 1.030/1.030 biên open/close, 0 trùng khóa. Có reference UTC cho R13. [Review R12](reviews/GD0-R12_TechLead_review.md) |
| GD0-R11-C-TESTER | Agent 02 | 1–3 | CSV EA C PAPER run `2026120301` | Đủ 11 CSV. META xác nhận audit ACTIVE, EMA200 và không thiếu H4. Compile screenshot riêng chưa lưu. |
| GD0-R14-C-TV | Agent 01 | 1–3 | Đã nhận Pine Logs preset C | Đã nghiệm thu 16 vị thế CORE. R13 đã đối chiếu với EA C. [Review R14](reviews/GD0-R14-TVC_review.md) |
| GD0-R13-C-PARITY | Agent 03 | 1–3 | Pine Logs C, MT5 PAPER C, bảng UTC R12 | Đạt kiểm kỹ thuật ba tiêu chí trên CORE C. Tick dùng hồ sơ R5D chung và ghi điều kiện lịch lễ. [Review C](reviews/GD0-R13-C-PARITY_review.md) |
| GD0-R5D-DATA-RUN | Agent 03 | 4 | Đã kiểm cặp CSV và lịch công bố | PASS 4(b). Cửa sổ Good Friday 0 tick, err=0. PO bỏ qua xác nhận riêng của broker theo GD0-DEC-009. [Review R5D](reviews/GD0-R5D-DATA-RUN_review.md) |
| GD0-R3-M01-M02-RUN | Agent 03 | 2 | Nếu lượt mới có sai khác cần tái hiện, dùng R3-PINE-PREP, Diagnostic A/B và chứng cứ MT5 cùng server | Dự phòng. M01/M02 của replay A/B đã có bằng chứng định lượng từ dữ liệu lịch sử. |
| GD0-R9-GATE-REVIEW | Tech Lead | 1–4 | Hồ sơ A/B/C và GD0-DEC-009 | PO phê duyệt ĐI GĐ1 cho A/B/C ngày 03/12/2026. |

Hai ứng viên PR #1/#2 và preset C giữ local trong lúc chờ PO xác nhận quyền push. Đã có căn cứ NY-close từ broker cho `OANDA_Global-Demo-1`. Kiểm đúng server trên file trả về khi áp dụng quy tắc cho R1/R12/R5D và Tester C. PO cho bỏ qua bước xác nhận riêng phiên tối 02/04. Giả định phiên nghỉ được ghi trong GD0-DEC-009. [GD0-DEC-008](DECISIONS.md#gd0-dec-008--điều-kiện-kích-hoạt-và-nghiệm-thu-bằng-chứng-cổng-0)

## Backlog sau GĐ0

Việc đầu tiên sau khi PO mở GĐ1 là chạy EA ở chế độ AUTO chỉ trong Strategy Tester, Every tick based on real ticks, cho các preset được PO cho qua cổng. Dùng lượt này đo spread tại deal.

Native Adapter R3, STATEFUL, kiểm kê toàn kho tick và backtest dài hạn thuộc phạm vi xét sau quyết định mở GĐ1. Preset C chỉ được backtest dài hạn khi parity C đã đạt và PO cho mở phạm vi đó.

## GĐ1 — Đo spread tại deal trước

| Mã | Chủ trì | Phụ thuộc | Trạng thái và điều kiện đóng |
|---|---|---|---|
| GD1-EXEC-001 | Agent 02 | GD1-DEC-001, nguồn EA đối chiếu GĐ0 | Đạt nghiệm thu offline tại a2c8124. 187 test và 3 hash baseline đạt. Đã kích hoạt GD1-BUILD-001. [Review](reviews/GD1-EXEC-001_TechLead_review.md). |
| GD1-BUILD-001 | PO | GD1-EXEC-001 đã được Tech Lead review | Đạt. Ảnh và log xác nhận compile 10aa744 lúc 11:27:21, 0 lỗi, 0 cảnh báo. Khóa SHA-256 source và EX5. Đã nhận ảnh đặc tả XAUUSD.sml. |
| GD1-BUILD-001-F2 | Agent 02 / Tech Lead | Bằng chứng GD0 trước khi ghi đè | Gói GD1 đã kiểm SHA-256. Hoãn khôi phục nguyên trạng GD0 vì chưa có bằng chứng định danh source cũ và EX5. Không dùng bản trùng tên tại Experts/GD0. |
| GD1-LOT-001 | Agent 02 | Build 10aa744 và quyết định PO về bước lot | Đạt nghiệm thu offline ở 247a0cd, 200 test. Đã khóa SHA source và bàn giao compile GD1-BUILD-002. |
| GD1-BUILD-002 | PO | GD1-LOT-001 đạt review Tech Lead | Đạt. Compile đúng 247a0cd lúc 12:29:32, 0 lỗi, 0 cảnh báo; đã đối chiếu ảnh, log và hash source/EX5. [Checklist](reviews/GD1-BUILD-002_PO_checklist.md). |
| GD1-SPREAD-001 | PO | Build đã xác minh | Đã chạy đủ A/B/C. 228/228 deal khớp theo ticket với Journal. Chưa chốt độ đại diện của mẫu spread do 166 TIE_CONFLICT. [Checklist](reviews/GD1-SPREAD-001_PO_checklist.md). |
| GD1-SPREAD-REVIEW-PREP | Agent 03 | Không phụ thuộc file PO | Đạt chuẩn bị offline tại 20891f4, 209 test đạt. Tách theo CONFIG_ID/RUN_ID và từ chối lượt lặp. Chờ kết quả GD1-SPREAD-001 để nghiệm thu runtime. [Review](reviews/GD1-SPREAD-REVIEW-PREP_TechLead_review.md). |
| GD1-SPREAD-REVIEW | Agent 03 | Đầu ra GD1-SPREAD-001 | Đóng đo spread với cận có điều kiện và số mẫu xác định theo preset. PnL ròng khớp Journal, B giữ ghi chú khoảng nghỉ phiên. Xem review GD1-QUOTE-004. [Review](reviews/GD1-SPREAD-001_TechLead_review.md). |

| GD1-QUOTE-001 | Agent 03 | Audit A/B/C GD1-SPREAD-001 | Đã tái lập 166 deal trên 117 mốc. 58 ca tham khảo chéo lượt, 22 mơ hồ, 86 thiếu quote thứ hai. Chỉnh công cụ offline trước commit. [Review](reviews/GD1-QUOTE-001_TechLead_review.md). |
| GD1-QUOTE-002 | Agent 02 | Kết quả GD1-QUOTE-001 | Đã nhận chẩn đoán B 202612030107 trên cửa sổ thực tế 01–28/11. 25/96 quote đạt, 71 PAIR_CONFLICT, 0 thiếu tick giữa hai nguồn. Lượt hẹp sau đó bị từ chối do trùng RUN_ID. Giữ số ròng 325 USD, chưa chốt spread tại deal. [Review](reviews/GD1-QUOTE-002_TechLead_review.md). |

| GD1-QUOTE-003 | Agent 03 | B chẩn đoán 202612030107 | Đã đối soát cận độc lập, 247 test. 0 quote khớp mới được xác định; dùng cận có điều kiện. [Review](reviews/GD1-QUOTE-003_TechLead_review.md). |
| GD1-QUOTE-004 | PO | Build ac86e68 đã khóa và B có dữ liệu cùng schema | Đã đối soát A 68/68 và C 64/64 deal; cận spread A/B/C tái lập cùng phương pháp, không còn lượt cần chạy cho bước này. [Review](reviews/GD1-QUOTE-004_TechLead_review.md). |

| GD1-BACKTEST-PREP | Agent 03 | GD1-DEC-001 và GD1-QUOTE-004 | R3 đạt offline sau cập nhật Lead, 310 test. Kiểm lại cửa sổ VN đầy đủ và seed H4 với dữ liệu tháng 11. Sẵn sàng bàn giao GD1-BACKTEST-001. [Review](reviews/GD1-BACKTEST-PREP_TechLead_review.md). |

| GD1-BACKTEST-001 | PO | GD1-BACKTEST-PREP đạt offline | A/B/C chạy xong, 3.308/3.308 deal khớp Journal. Cả ba dưới ngưỡng net/PF/E trên kết quả đối soát; giữ cờ cần đối chiếu gap. Đề xuất PO không chọn preset. [Review](reviews/GD1-BACKTEST-001_TechLead_review.md). [Checklist](reviews/GD1-BACKTEST-001_PO_checklist.md). |

## Đóng hồ sơ GĐ1

| Mã | Chủ trì | Phụ thuộc | Trạng thái |
|---|---|---|---|
| GD1-GATE-001 | Tech Lead / PO | GD1-BACKTEST-001 hoàn tất | Đã đóng. PO duyệt DỪNG và không chọn preset A/B/C theo GD1-DEC-003, không mở GĐ2. [Báo cáo](gates/GD1_GATE_1.md). |
| GD1-RETRO-001 | Agent 03 / Tech Lead nghiệm thu | GD1-DEC-003, sáu lượt AUTO đã có, GD1-RETRO-EXIT-001 | Bản tổng hợp trước đây làm nguồn kiểm chứng. [Báo cáo chính thức theo yêu cầu PO](gates/GD1_POSTMORTEM.md). |
| GD1-RETRO-EXIT-001 | Agent 02 | DEALS/ORDERS/POSITION/SLMOVE của sáu lượt | Đã nghiệm thu phân loại thoát đủ 884 vị thế, mỗi vị thế thuộc một nhóm. |
| GD1-POSTMORTEM-001 | Tech Lead, Agent 02 và 03 đối chiếu ngoại tuyến | GD1-DEC-003 và các lượt đã có | Hoàn tất, kết luận K1. [Báo cáo](gates/GD1_POSTMORTEM.md). |
| GD1-PROPOSAL-001 | Tech Lead | Mục 4 văn bản PO | Hoàn tất [Đề xuất 1](proposals/MANUAL_TRADING_RISK_JOURNAL.md). Chờ PO quyết định trước khi triển khai. |
| GD1-PROPOSAL-002 | Tech Lead | Chỉ kích hoạt nếu hậu kiểm kết luận K2 | Không kích hoạt vì hậu kiểm kết luận K1. |

PR #1 (Pine) và PR #2 (EA) đều mở ở trạng thái Draft theo kiểm tra GitHub ngày 03/12/2026. Giữ Draft và không merge theo quyết định PO. Quyền hiển thị repo chờ PO chọn giữ PUBLIC hoặc chuyển PRIVATE.


Ứng viên GĐ0 đã kiểm hiện từ chối AUTO trong cấu hình và có đường đặt lệnh bị khóa khi compile. Đổi Mode trong SET chưa tạo được deal. PO đã chạy ba lượt đo spread và ba lượt backtest cố định 01–10/2026 trên ứng viên GĐ1 đã khóa. Walk-forward và lưới độ bền chưa chạy.

## Chương trình sau EMA 9/20

| Mã | Chủ trì | Phụ thuộc | Trạng thái / Điều kiện nghiệm thu |
|---|---|---|---|
| A-SPEC-001 | Tech Lead | R1-DEC-001, đề xuất công cụ đã có | Hoàn tất đặc tả và ma trận nghiệm thu. [Bàn giao A-V1-001](tasks/A-SPEC-001_RISK_JOURNAL_V1.md). |
| A-V1-001 | Agent 02 | A-SPEC-001 | Candidate sửa 611cc0e đã được Tech Lead kiểm ngoại tuyến tại A-BUILD-001; không có finding cụ thể cần sửa thêm. |
| A-BUILD-001 | Tech Lead; Decision Owner review | Candidate 611cc0e | OFFLINE VERIFICATION PASS: reconciliation sạch, Python 59/59, ba baseline hashes trùng. Candidate sẵn sàng cho PO compile/self-test. COMPILE/RUNTIME chưa chạy; checklist tại [báo cáo A-BUILD-001](reviews/A-BUILD-001_OFFLINE_VERIFICATION.md). |
| A-GATE-001 | PO thao tác, Tech Lead nghiệm thu | A-BUILD-001; Decision Owner chấp nhận build, self-test và runtime | Chưa mở. Chờ PO compile hai file MQL5, chạy COPILOT SELFTEST trên Demo và gửi đủ smoke-test evidence. |
| R1-PREREG-001 | Tech Lead điều phối Quant review; Decision Owner duyệt cuối | Nguồn chương trình mục 3.1–3.6 và quyết định cách hiểu | `R1-PREREG-LOCK-001` (`R1-DO-003`): Đã đối chiếu 18 quyết định, hoàn thiện [đặc tả cuối](research/R1_PREREGISTRATION.md), [bảng quyết định](research/R1_PREREG_DECISIONS.md), và [báo cáo review độc lập](reviews/R1-PREREG-LOCK-001_INDEPENDENT_REVIEW.md); giữ bản draft/decision packet cũ làm audit trail. Không tự kích hoạt `R1-DATA-001` cho tới khi checkpoint review hoàn tất. |
| R1-DATA-001 | Agent 01 / Quant Research, PO xuất trên MT5 | R1-PREREG-001 (`08ca64d`) | `DATA_PARTIAL` (`R1-DO-004`, checkpoint `d0c3cc65`): Đã hoàn tất erratum F01–F03 (`08ca64d`), kiểm kê spec `XAUUSD.sml` và `spreaddiag` 11/2026 (`24` ngày). Thiếu real ticks/M1 2025 (+ warm-up 2024) và lịch tin USD 2025 (`BLOCKED_DATA_AUTHORITY`). |
| R1-DATA-002 | Data / Quant Research Agent | R1-DATA-001 (`d0c3cc65`), `R1-DO-006` | Đang triển khai trên nhánh `research/r1-xauusd-quant-to-bot` (base `d0c3cc65`). Data readiness hiện tại: `DATA_PARTIAL`. Thực hiện probe/export MT5 Demo (`OANDA_Global-Demo-1`, `XAUUSD.sml`), calendar export, timestamp/cost/symbol validation. Chưa mở `R1-DEV-ENGINE-001`. |
| R1-DEV-ENGINE-001 | Agent 03 | R1-DATA-001 | Chờ dữ liệu hợp lệ. Backtester Python có kiểm thử độc lập về thời gian, fill, chi phí và vị thế. |
| R1-H1-DEV / R1-H2-DEV | Tech Lead | R1-DEV-ENGINE-001 | Chờ engine. Hai verdict DEV độc lập, lưu riêng trong hồ sơ cổng. |
| R1-H1-EA / R1-H2-EA | Agent 02 | Giả thuyết tương ứng đạt DEV | Chờ kết quả. EA và đối chiếu Python–EA trên ba tháng DEV. |
| R1-H1-HOLDOUT / R1-H2-HOLDOUT | PO chạy Tester, Tech Lead nghiệm thu | DEV + parity của từng giả thuyết đạt | Khóa. Mỗi baseline chỉ chạy một lần, báo cáo riêng. |
| R1-H1-FORWARD / R1-H2-FORWARD | PO và Tech Lead | HOLDOUT tương ứng đạt | Khóa. Paper trên demo ít nhất 8 tuần, không gộp hai kết quả. |

Luồng A độc lập với R1. Nếu cả H1 và H2 trượt, đóng nghiên cứu chiến lược tự động theo quyết định Cố vấn. EMA 9/20 giữ đóng.
