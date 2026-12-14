# Quyết định dự án AI Trading Copilot

## GD0-DEC-001 — Repo và broker

Quyết định gốc của PO về repo PUBLIC và phạm vi công khai mã/preset A/B lưu tại [GD0-DEC-001](decisions/GD0-DEC-001.md). Môi trường OANDA Demo đã được dùng cho bằng chứng GĐ0.

## GD0-DEC-002 — Preset C

PO đóng băng danh sách A/B/C. Preset C V31-C-20261202 kế thừa B với useHTF bật, khung H4 và EMA200. Tech Lead dùng bản JSON ABC riêng để giữ SHA của baseline A/B. Cửa sổ 02–27/11/2026 giờ VN dùng chấm parity cả ba preset.

Khi tất cả tiêu chí cho A/B đã đạt mà C còn thiếu parity, Leader có thể trình phương án mở GĐ1 riêng cho A/B. PO quyết định bằng văn bản. C phải đạt parity trước khi được backtest dài hạn.

## GD0-DEC-003 — Tổ chức công việc bất đồng bộ

Áp dụng quyết định PO từ 02/12/2026, theo quy tắc làm việc mới. Thành phần quy định về hạn, lịch và họp trong các prompt trước đã hết hiệu lực. Công việc tiến theo mức ưu tiên, phụ thuộc và bằng chứng nghiệm thu.

- Tech Lead duy trì trạng thái tại [TASKS](TASKS.md), tự tổ chức và quyết định kỹ thuật trong phạm vi đã giao. Trao đổi với PO khi cần thao tác, quyết định hoặc duyệt Báo cáo cổng. Khi cần thao tác, gửi một checklist đánh số, nêu tên file trả lại.
- Tech Lead gửi Báo cáo cổng và bằng chứng bằng văn bản khi đủ điều kiện. PO trả lời ĐI / LÀM LẠI / DỪNG bằng văn bản. Hồ sơ ghi đúng phạm vi preset được PO duyệt.
- PO quyết định việc mở GĐ tiếp theo, thay tiêu chí cổng, đổi logic giao dịch/giá trị preset/danh sách preset, merge main, đổi độ hiển thị repo, các việc liên quan tài khoản hoặc tiền thật, và chi phí phát sinh.
- Nghiên cứu GĐ0 dùng PAPER và Tester theo phạm vi hiện có. Mã làm việc và dữ liệu thô tuân thủ quy định baseline và bảo mật.

## GD0-DEC-004 — Tiếp tục kỹ thuật khi chờ bằng chứng runtime

Tech Lead tách hỗ trợ định danh C của CLI khỏi dữ liệu runtime. Dùng worktree riêng dựa trên đầu PR #3 để tránh các thay đổi đang có ở worktree khác. Giữ nguyên thuật toán ghép theo nến tín hiệu UTC và hướng. Schema BAR/CANDIDATE H4 có cột bổ sung riêng cho C. CLI kiểm trạng thái dữ liệu và thời điểm mở H4. Nghiệm thu tích hợp chờ file Tester thực.

Dùng một gói PO cho R1, R2 và R14 CORE. Yêu cầu EXT phát sinh khi cần đối chiếu lượt kéo dài. Hội tụ EMA H4 và ranh giới UTC được xác minh bằng chuỗi H4 thật và Pine. Giữ các thay đổi có ảnh hưởng hành vi C trong đúng port đã được PO giao.

## GD0-DEC-005 — Điều phối tích hợp và xử lý phát hiện R7

Chuẩn bị R12/R13 trên nền PR #3 để review công cụ và CI trong một lượt. Giữ PR #3 Draft cho tới khi candidate sẵn sàng. Merge main cần PO duyệt bằng văn bản. PR #1 và #2 đồng bộ sau khi workflow đã vào main. Pine C giữ file độc lập; tài liệu QA local làm bằng chứng.

PR #2 công khai chứa mã thư mục dữ liệu MT5 trùng thư mục máy PO. Bản sửa tiến về phía trước đã được chuẩn bị để loại giá trị khỏi đầu nhánh mới. PO quyết định cách xử lý phần lịch sử đã công khai.

## GD0-DEC-006 — Spread PAPER tại Cổng 0

PO chọn giữ EA ở chế độ PAPER cho Cổng 0. R1 báo số mẫu và số quote thiếu, trung vị, p90 và tỷ lệ bằng 0 của Ask − Bid tại bước xử lý tín hiệu. Tiêu chí 3 dùng dung sai bằng 0,5 lần spread trung vị của mẫu ENTRY hợp lệ được ghép với tín hiệu R1. Quote EXIT được thống kê riêng. PnL MT5 PAPER hiện tại chưa trừ spread. Spread tại lần khớp deal ghi “đo ở GĐ1”.

Sau khi PO cho mở GĐ1, việc đầu tiên là chạy EA ở chế độ AUTO chỉ trong Strategy Tester, Every tick based on real ticks, cho các preset được PO cho qua cổng. GĐ0 tiếp tục dùng checklist PO đã nhận.

## GD0-DEC-007 — Tích hợp PR #3 và xử lý lịch sử công khai

PO duyệt merge PR #3 tại đúng HEAD `0e8fde84f7beafa1e7e005a71a70768adca17baf`, sau khi Tech Lead kiểm diff về dữ liệu thật, token và số tài khoản. Merge đã hoàn tất tại `b4333944aa0734e55ec5487c8e48f47621f88c6f`.

Theo kết quả quét phạm vi PR #2, phát hiện chỉ gồm mã thư mục dữ liệu MT5. Giữ lịch sử Git theo quyết định của PO. Repo đang PUBLIC và giữ cấu hình hiện tại trong khi lựa chọn về quyền hiển thị còn bỏ trống. [Bằng chứng rà soát](reviews/GD0-R7-PREFLIGHT_TechLead_review.md).

## GD0-DEC-008 — Điều kiện kích hoạt và nghiệm thu bằng chứng Cổng 0

Tech Lead giữ refs đã khóa cho phần chuẩn bị, giao riêng phần tiếp nhận và phân tích dữ liệu thật theo [danh sách task](TASKS.md). Scope A/B/C, ngưỡng và điều kiện PO duyệt thực hiện theo các quyết định hiện hành. Số từ replay, số tạm tính và bằng chứng runtime được ghi đúng nguồn trong Báo cáo cổng.

- R2 dùng cùng điều kiện và cutoff hết ngày 27/11 VN. Kiểm đủ nguồn trước khi truy nguyên giá một tick. Việc xác định được giao dịch sau 17:00 VN giải thích thay đổi số lượng đã ghi nhận trong hồ sơ.
- Bằng chứng lịch sử AUDIT3L, các khóa trùng với AUDIT2 A/B và MT5 Inspector đủ giải thích M01/M02 của lượt replay. Giữ Pine Diagnostic dự phòng nếu lượt mới thay đổi phạm vi hoặc cần tái hiện trạng thái. [Đối chiếu M01/M02](reviews/GD0_LEADER_TASKS_20261202_evidence.md)
- Với R1, báo trung vị và dung sai theo từng CONFIG_ID, kèm phép tính gộp A/B để kiểm độ nhạy. Nếu hai cách dẫn đến kết luận khác và hồ sơ PO chưa quy định phạm vi mẫu, Tech Lead đưa cả hai kết quả cho PO xác nhận trước khi ký kết luận Tiêu chí 3.
- Với preset C, xác nhận quy tắc giờ server, biên H4 và EMA trên dữ liệu thật trước khi Leader duyệt checklist Tester. Báo riêng thời gian đóng quan sát trực tiếp và thời gian dựng từ giờ mở. Kiểm dấu close − EMA200 với lý do từ chối HTF trên log thật vì parser hiện xác thực schema và nguồn thời gian. F8 đã khóa cho bước compile. Chỉ phát hành checklist PAPER C khi đã xác định nguồn Bid/Ask ENTRY cùng lượt dùng chấm Tiêu chí 3 theo GD0-DEC-006. Ứng viên audit riêng cần khóa SHA và kiểm hồi quy trước khi PO chạy.
- Với R5D, kiểm metadata của script và đúng Demo/symbol, cặp CSV cùng RUN_ID, trạng thái lần gọi và độ phủ theo hồ sơ R5. Căn cứ lịch giờ server và lịch đóng/mở phiên Good Friday phải gắn với môi trường thực tế. Kết quả targeted hoặc đếm tick theo ngày là thành phần của hồ sơ độ phủ; đối chiếu thêm các khoảng thiếu trong phiên trước khi chấm Tiêu chí 4.
- GitHub đang PUBLIC. Quyền push các ứng viên local, gồm preset C, chưa xác nhận. Giữ các ứng viên local và chờ PO khi cần phát hành.
- Hướng dẫn MT5 của OANDA Global Markets ghi server Demo `OANDA_Global-Demo-1` và quy tắc đóng ngày New York với server UTC+2 giờ chuẩn, UTC+3 giờ mùa hè. Đã kiểm đúng tên server xuất hiện trong log kết nối local. Dùng NY-close khi lượt PO xác nhận đúng server này qua Settings/SPEC. Nếu lượt thực tế mang server khác, yêu cầu căn cứ cho server đó trước khi quy đổi. [Hướng dẫn MT5 của OANDA Global Markets](https://help.oanda.com/bvi/en/faqs/mt5-user-guide-bvi.htm)

## GD0-DEC-009 — Xử lý khoảng Good Friday trong hồ sơ A/B

Ngày 03/12/2026, PO chọn bỏ qua bước liên hệ OANDA để xác nhận lại phiên tối 02/04 giờ New York và tiếp tục task khác. Hồ sơ ghi khoảng này phù hợp với giả định đóng phiên theo lịch nghỉ công bố và truy vấn sạch R5D trả 0 tick. Phần 4(b) đã PASS. Phần 4(c) ghi giả định vì chưa có xác nhận riêng theo symbol/server. Quyết định này không phải phê duyệt mở GĐ1.

## GD0-DEC-010 — Lượt PO chạy PAPER C với audit quote

R12 đã xác nhận biên H4 hai nguồn, R14 đã có Pine Logs CORE C. Tech Lead duyệt ứng viên audit local `e39bb2f` cho PO compile và chạy một lượt PAPER C khi MetaEditor báo 0 lỗi. Source SHA-256 `66571294300839e10d80cfad4885d7e815a12997f407f141207812528c882a5e`, SET C SHA-256 `41a10002df7717446caf94e48c42c9a7ddd1e0a6311e4a3324d69dda5ae3f1f8`. Dùng ảnh compile của đúng ứng viên runtime để xác nhận build. Kiểm tĩnh đã xác nhận phần nền F8 trùng từng byte sau khi gỡ các đoạn audit thêm vào, nên checklist lượt này tập trung compile đúng ứng viên có quote.

Trong Tester chọn OANDA_Global-Demo-1, XAUUSD.sml M5, tick thật, 2.500 USD, Optimization Off, ngày server 01/11–28/11/2026. Sau khi nạp SET giữ PAPER, chọn SRV_TZ_NY_CLOSE, giữ GMT 99, bật SpreadDiag và giữ LogCSV/LogCandidates bật. Ảnh compile và META trong runtime sẽ xác nhận việc triển khai. Chỉ dùng do PO chạy trên Demo trong phạm vi Cổng 0.

## GD1-DEC-001 — PO duyệt mở GĐ1 cho A/B/C

Ngày 03/12/2026, PO quyết định **ĐI GĐ1 cho A/B/C**, theo phạm vi backtest tick thật trong MT5 Strategy Tester và chấp nhận giả định lịch nghỉ Good Friday tại GD0-DEC-009.

- **Tiêu chí Cổng 1 giữ nguyên theo tài liệu bối cảnh.** Backtest tick thật 01–10/2026, có walk-forward và lưới độ bền đã định. Ngưỡng gồm ít nhất **150 vị thế**, **PF sau chi phí ≥ 1,3**, **expectancy sau chi phí > +0,15R**, giai đoạn **01–10/2026 tự nó dương** và **tham số lân cận cũng có lãi**. [Tài liệu bối cảnh](requirements/01_BOI_CANH_DU_AN.md#5-lộ-trình-và-cổng)
- **Luật chọn preset.** Chỉ xét preset đạt đủ mọi tiêu chí. Khi nhiều preset đạt, chọn theo expectancy walk-forward sau chi phí. Nếu chênh lệch expectancy **< 0,05R**, chọn preset ít bộ lọc hơn theo thứ tự **A < B < C**. Khi một preset có dưới 150 vị thế, ghi **“chưa đủ dữ liệu”** và giữ nguyên ngưỡng.
- **Lượt chạy đầu tiên.** Đo spread tại lần khớp deal cho A/B/C bằng AUTO chỉ trong MT5 Strategy Tester, mô hình Every tick based on real ticks. Mọi kết quả hiệu suất GĐ1 báo cáo sau chi phí. Đối chiếu giá khớp với commission, swap và fee theo lịch sử Tester, ghi rõ dữ liệu chi phí còn thiếu và tránh tính spread hai lần khi giá khớp đã phản ánh Bid/Ask.
- **Bằng chứng build.** Lưu ảnh MetaEditor có tên source và kết quả compile, SHA-256 source dùng để compile và SHA-256 bản EX5 được Tester dùng. Khóa build và SET theo từng lượt. Giữ EX5 và dữ liệu thô ngoài Git.
- **Rủi ro độ phủ tick trong phiên.** Kiểm các khoảng trống trong ngày theo lịch đúng symbol/server. Nếu một khoảng trống ảnh hưởng hoặc làm kết quả lệnh không thể xác minh, báo thời điểm UTC, CONFIG_ID, khóa tín hiệu hoặc deal liên quan và tác động quan sát được. Kết quả đếm tick theo ngày là bằng chứng riêng.
- **Phạm vi.** Giữ A/B/C và lưới độ bền đã định. Mọi đề xuất thêm preset hoặc thay phạm vi tối ưu cần PO quyết định. Push, merge, phát sinh chi phí và tiền thật tiếp tục cần PO duyệt riêng. PO thực hiện compile và các lượt Tester trên máy PO.

## GD1-DEC-002 — PO duyệt xử lý bước lot MT5

Ngày 03/12/2026, PO duyệt làm tròn xuống từng chân theo bước lot MT5 và bỏ cả tín hiệu nếu một chân bắt buộc xuống dưới lot tối thiểu.

- Áp dụng cho đường AUTO của GĐ1 trong MT5 Strategy Tester sau khi quy đổi khối lượng Pine sang lot MT5. Kiểm tra cả hai chân trước lệnh đầu tiên. Chân có số lượng gốc bằng 0 theo preset không được coi là chân bắt buộc.
- Audit ghi khối lượng Pine, lot trước làm tròn, lot yêu cầu và lot thực khớp. Verifier đối soát khối lượng deal, PnL sau chi phí và lý do bỏ tín hiệu.
- Giữ preset, logic giao dịch Pine và chế độ PAPER. Bản sửa cần Tech Lead nghiệm thu và PO compile với ảnh và SHA mới trước lượt đo spread.

## GD1-DEC-003 — PO quyết định DỪNG và đóng GĐ1

Ngày 03/12/2026 · PO gửi Tech Lead · [Tham chiếu Báo cáo Cổng 1](gates/GD1_GATE_1.md)

## 1. Quyết định

**DỪNG.** Đóng GĐ1. Không chọn preset A, B hay C. Không mở GĐ2.



Căn cứ: trên 01–10/2026, MT5 Strategy Tester, real ticks, sau chi phí, cả ba preset đủ số vị thế (237 / 380 / 210) nhưng trượt đồng thời PnL ròng, PF ≥ 1.30 và expectancy > +0.15R. Theo luật chọn preset đã duyệt trước khi chạy, không preset nào đủ điều kiện xếp hạng. Walk-forward và lưới độ bền không cần thực hiện vì không thể đảo ngược kết quả âm trên toàn kỳ.



PO ghi nhận quy trình cổng đã hoạt động đúng mục đích: ngăn việc đưa một chiến lược không có lợi thế vào giao dịch thật.

### Hồ sơ thực hiện

[Báo cáo rút kinh nghiệm GĐ1](gates/GD1_POSTMORTEM.md) và [danh sách công việc đóng hồ sơ](TASKS.md). Quyết định về quyền hiển thị repo còn chờ PO. Các quy tắc không hạn chót, không họp, Leader tự chia task tiếp tục áp dụng.

## R1-DEC-001 — Đóng EMA 9/20 và mở hai luồng theo ủy quyền của PO

Văn bản Cố vấn do PO chuyển đã chốt việc đóng EMA 9/20 và cho thực hiện hai luồng độc lập. Luồng A là Copilot quản lý rủi ro và nhật ký giao dịch tay XAUUSD trên MT5. Luồng B chỉ kiểm định H1 và H2 của R1, dừng hẳn nghiên cứu chiến lược tự động nếu cả hai trượt. Luồng A vẫn tiếp tục nếu B dừng. PO nhận câu hỏi và báo cáo cổng, chuyển Cố vấn khi cần. Các quyết định dùng tiền hoặc tài khoản thật, phát sinh chi phí, quyền hiển thị repo và merge vào main thuộc PO.

Tag `ema920-closed` dùng cùng commit hồ sơ với `gd1-closed`. Giữ K1 và kết quả Cổng 1. Cấm mở rộng EMA 9/20 bằng preset D, tách Long/Short hay biến thể khung lớn.

### Cách hiểu vận hành đã chọn trước DEV

- Trình tự R1 cho từng giả thuyết là khóa đặc tả bằng commit, kiểm dữ liệu DEV, kiểm định DEV, đối chiếu Python–EA, HOLDOUT một lần cho baseline đủ điều kiện, rồi FORWARD nếu đạt. Mỗi giả thuyết có hồ sơ và trạng thái riêng. Chỉ phân tích dữ liệu DEV sau khi có commit chứa đặc tả đầy đủ. HOLDOUT không làm đầu vào để đổi luật giả thuyết còn lại.
- Dữ liệu FORWARD là paper trên demo. AUTO chạy trong Strategy Tester ở bước đối chiếu hoặc HOLDOUT theo phạm vi chương trình. Copilot A không phát tín hiệu và không gửi lệnh. Kill-switch khóa phần luồng do Copilot kiểm soát và cảnh báo PO. Việc nhập lệnh trực tiếp ngoài Copilot cần được mô tả và kiểm riêng khi chốt phạm vi khóa.
- Khi báo cáo parity, ghi hai mẫu số theo vị thế và đối soát hai chiều. Cách đo dự kiến là ghép một–một theo mã giả thuyết, symbol, thời điểm tín hiệu UTC và hướng, cả recall và precision đạt 95%. Chốt chính xác khóa thời gian và ba tháng DEV cố định trong commit đặc tả. Dự kiến chọn 01–03/2025 nếu đủ dữ liệu, hoặc ghi ba tháng liên tiếp theo tiêu chí độ phủ độc lập với kết quả trước khi chạy.
- Lưới độ bền dự kiến dùng láng giềng trực giao, mỗi lần đổi đúng một nấc trong một trục. HOLDOUT chạy baseline được khóa. Q1–Q4 theo quý lịch của cửa sổ DEV đã chuẩn hóa. Giữ nguyên toàn bộ ngưỡng Cố vấn giao.

### Điểm cần bổ sung từ mục 3.2–3.5

Đoạn văn nhận được có lý do kinh tế, lưới và cổng, nhưng thiếu bảng quy tắc giao dịch đủ để tái lập. Các cách hiểu H1/H2 dưới đây được ghi trước khi đọc DEV và chỉ là đề xuất. PO chuyển yêu cầu làm rõ cho Cố vấn theo luồng đã chỉ định.

- H1: đề xuất dùng mốc 08:00 theo `Europe/London`, DST theo múi giờ đó, và chốt biên Á từ nến đã đóng trước mốc mở London. Cần nội dung gốc xác định khung nến, giờ đầu phiên Á, break theo tick hay nến đóng, cửa sổ có tính biên cuối, reset, số entry và xử lý nếu chạm hai cạnh. Nếu ô baseline chưa được ghi ở bản gốc, ứng viên đề xuất là TP 2R, SL giữa range và cửa sổ 3 giờ.
- H2: đề xuất PDH/PDL lấy từ ngày giao dịch broker đã đóng gần nhất, sweep dựa trên high/low và xác nhận quay lại bằng close của nến hoàn tất. Cần khung nến, ATR input và bar tham chiếu, quy tắc hai hướng, giờ giao dịch, SL, số entry và cách phối hợp khi lưới có cả mức phiên Á. Nếu ô baseline chưa được ghi, ứng viên đề xuất là TP 2R, độ xuyên 0,1×ATR và PDH/PDL.
- Cả hai: cần quy tắc fill/thoát khi cùng nến chạm SL và TP, qua phiên và hết kỳ. HOLDOUT yêu cầu 6/11 tháng dương nhưng chỉ ghi “2026”. Đề xuất 01/01 00:00 đến trước 01/12/2026 00:00 giờ VN. Cần xác nhận ngày cắt, cách gán tháng theo tín hiệu, cách bỏ tháng tốt nhất và liệu 18 ô tính cả baseline. Dự kiến bỏ tháng có PnL ròng USD cao nhất và tính lại expectancy từ tập vị thế còn lại, giữ cùng đường vốn.
- Chốt nguồn spread theo giờ và quy tắc intrabar nếu cần M1. Đề xuất tính trung vị Ask − Bid trên các tick quote trong từng giờ UTC của mẫu 2026 có sẵn, nhân 1,25. Audit chỉ có spread quanh deal thì không đủ đại diện cho toàn bộ 24 giờ. Ô giờ thiếu mẫu cần được xác định trước khi chạy. Với nến M1 không rõ thứ tự, đề xuất chọn SL trước nếu cả SL và TP khả dĩ trong cùng nến. Khoản 0,02R áp dụng mỗi lần thực khớp stop/market theo văn bản; cần khóa cách quy đổi vào giá và hạch toán.
- Bản gửi có mục “Phạm vi tối thiểu (v1)” của A nhưng thiếu danh sách ngay dưới tiêu đề. Tạm dùng [Đề xuất 1](proposals/MANUAL_TRADING_RISK_JOURNAL.md) làm căn cứ soạn đặc tả A, gồm tính lot, kill-switch, khóa theo lịch tin do PO cấp và nhật ký. Mốc chốt phạm vi là checklist nghiệm thu demo, không phụ thuộc B.

[Bản trích đặc tả R1 và các điểm còn mở](research/R1_PREREGISTRATION_DRAFT.md). Bản này chưa phải preregistration; chưa cấp quyền đọc DEV hoặc mở HOLDOUT.

## R1-DO-001 — Checkpoint A-BUILD-001 và R1-PREREG-001

Ngày 11/12/2026, thực hiện đúng hai work package A-BUILD-001 và R1-PREREG-001. Giữ hai luồng A/B độc lập. Không mở DEV, HOLDOUT, Gate A hoặc task downstream.

### A-BUILD-001 — Bằng chứng candidate

- Candidate được khóa cho gói PO compile/self-test: 611cc0e078fcfbd2d6f91ae3af130eddfeed233d, branch claude/a-v1-001-risk-journal. Báo cáo đối chiếu và checklist: [A-BUILD-001 Offline Verification](reviews/A-BUILD-001_OFFLINE_VERIFICATION.md). Candidate chứa report A-V1-001-R1 và các sửa source được review; worktree không có source diff tracked sau SHA này.
- Chạy lại tại đúng candidate: python -B tools/copilot_ref.py check trả reconcile fixture: missing=0 extra=0 duplicate=0 mismatch=0 và copilot_ref check: OK (0 lech); python -B -m unittest discover -s tests -p "test_*.py" đạt 59/59.
- Ba hash baseline/Preset trong báo cáo A-V1-001-R1 đã được tính lại trên candidate và trùng: Pine C8401236B913D483E2679917B2C3154F10A85F600CC77DEED1D4DCE11922F6F4; EA 55612334122E982E21F741CD071C7CCBBB5F9994B79FF90EB064031BD43BBA07; config 146FACE21A1D5C827F07035846C5E2A7FF1FE9CBAE7C838FD7A76C73CD640F5E.
- Phạm vi khóa của A chỉ chặn xác nhận trong panel Copilot. Không chặn lệnh MT5 nhập ngoài panel và không tự đóng lệnh. Lịch là file local do PO nhập, không có nguồn tin tự động/red-news feed. Telegram là cảnh báo tùy chọn, mặc định tắt; outbox giả lập có bằng chứng offline, gửi Telegram thật chưa kiểm.
- Trạng thái tách riêng: OFFLINE VERIFICATION = PASS; COMPILE VERIFICATION = NOT RUN, chờ PO; RUNTIME VERIFICATION = NOT RUN, chờ PO Demo; GATE A VERDICT = NOT OPEN. Không suy ra compile/runtime PASS từ Python tests. Chưa có finding cụ thể cần Agent 02.

### R1-PREREG-001 — Quyết định phương pháp và trạng thái nguồn

- Áp dụng các quyết định tại chỉ thị R1-DO-001: baseline cố định, không xếp hạng grid; năm láng giềng trực giao mỗi giả thuyết đều phải E > 0; tháng best chọn theo tổng monthly net R, bỏ toàn bộ cohort rồi tính E lại trên vị thế còn lại; parity một-một với Recall và Precision tối thiểu 95%; M1 không rõ thứ tự phải được ghi nhận và mô phỏng bảo thủ; giữ nguyên cửa sổ/ngưỡng cổng và không mở rộng H1/H2 bằng filter mới.
- Ghi nhận dữ liệu năm 2026 đã từng xuất hiện trong nghiên cứu EMA 9/20. Không tuyên bố HOLDOUT R1 chưa từng được quan sát ở cấp chương trình.
- Các timestamp theo Asia/Ho_Chi_Minh, cohort tháng/quý, dung sai parity, xử lý R=NA và mọi luật H1/H2 được điền từ proposal vẫn chờ Decision Owner duyệt.
- Không tìm thấy R1_SOURCE_PROGRAM_2026-12-03.md trong checkout điều phối, worktree Copilot, Git history, thư mục tài liệu dự án hoặc kho attachments cục bộ đã rà. SHA kỳ vọng 1f2a2abf4f4c730e8ef245e66f72d3d08997588d5d9547cb5650b5bf61757906 chưa xác minh. Do đó trạng thái là PREREG_REVIEW_REQUIRED, không LOCKED; không commit bản khóa và không chạy DEV/HOLDOUT.
- Các đề xuất cũ tại R1-DEC-001 về cắt HOLDOUT trước 01/12 và chọn tháng theo net USD không thay chỉ thị hiện hành. Tag ema920-closed giữ nguyên, vẫn trỏ tới commit hồ sơ 132e9b612ef57c60e03663781046a91663c265ba.

## R1-PREREG-001-R1 — Xác minh nguồn thẩm quyền, gói quyết định và A-SCOPE-F01

Ngày 13/12/2026, hoàn tất đối chiếu nguồn thẩm quyền cho Luồng B và xác minh phạm vi Luồng A ở mức tài liệu/đặc tả (`PREREG_READY_FOR_DO_DECISION`, chưa khóa `PREREG_LOCKED`, chưa mở DEV/HOLDOUT/FORWARD).

- **Xác minh nguồn thẩm quyền:** Đã lưu nguyên văn [R1_SOURCE_PROGRAM_2026-12-03.md](research/authority/R1_SOURCE_PROGRAM_2026-12-03.md) với SHA-256 khớp `1f2a2abf4f4c730e8ef245e66f72d3d08997588d5d9547cb5650b5bf61757906`. Khôi phục đầy đủ H1/H2 baseline, lưới 18 ô và 5 láng giềng trực giao cho mỗi giả thuyết trong [R1_PREREGISTRATION_DRAFT.md](research/R1_PREREGISTRATION_DRAFT.md) (đáng chú ý: H1 Asian Range M5 từ `00:00 UTC` đến trước LO, lọc `0.5–2.0× ATR(D1,14)`, buffer vào lệnh `0.05×range`, thoát `20:00 UTC`, lọc tin đỏ `[LO, LO+3h]`; H2 PDH/PDL theo `17:00 America/New_York`, nến M15 `07:00–17:00 UTC`, SL buffer cố định `0.1×ATR(M15,14)` trên cả 18 ô, thoát `20:00 UTC`, giới hạn `1/mức/ngày`, `2/ngày`, lọc `±30 phút` tin đỏ).
- **Gói quyết định vận hành:** 18 điểm chưa quy định chi tiết (`R1-AMB-001`..`R1-AMB-018`) kèm phương án khuyến nghị, phương án thay thế, tác động định lượng và bộ synthetic test case được lập tại [R1_PREREG_DECISION_PACKET.md](research/R1_PREREG_DECISION_PACKET.md), chờ Tech Lead & Decision Owner chốt trước khi commit khóa đặc tả.
- **Xác minh `A-SCOPE-F01`:** Đối chiếu §2 tài liệu nguồn với [A-SPEC-001](tasks/A-SPEC-001_RISK_JOURNAL_V1.md) và candidate `611cc0e` ghi nhận 3 khác biệt phạm vi (daily loss kill-switch: realized-only/panel-lock vs thực+thả nổi `-2% equity`/EA đóng lệnh ở dòng 37 dù dòng 45 ghi không đặt lệnh; news filter: CSV local nhập tay vs nguồn miễn phí/cảnh báo khi PO mở lệnh; Telegram: chỉ cảnh báo khóa vs báo cáo cuối ngày/tuần). Cả 3 khác biệt đều bắt nguồn từ việc bản gửi 03/12 thiếu bảng v1 khi lập `R1-DEC-001`, dẫn tới dùng `MANUAL_TRADING_RISK_JOURNAL.md` lập `A-SPEC-001`. Không sửa source `611cc0e`; trình `A-SCOPE-DEC-001` để DO/PO quyết định giữ v1 hay mở phạm vi bổ sung.

## R1-DO-003 — Chốt 18 quyết định R1, A-SCOPE-DEC-001 và khóa đặc tả (R1-PREREG-LOCK-001)

Ngày 13/12/2026, Tech Lead & Decision Owner ban hành chỉ thị `R1-DO-003`, chốt chính thức 18 quy tắc vận hành (`R1-AMB-001`..`R1-AMB-018`) và quyết định phạm vi Luồng A (`A-SCOPE-DEC-001`):

- **Đặc tả cuối và bảng quyết định:** Lưu tại [R1_PREREGISTRATION.md](research/R1_PREREGISTRATION.md) và [R1_PREREG_DECISIONS.md](research/R1_PREREG_DECISIONS.md); giữ nguyên [R1_PREREGISTRATION_DRAFT.md](research/R1_PREREGISTRATION_DRAFT.md) và [R1_PREREG_DECISION_PACKET.md](research/R1_PREREG_DECISION_PACKET.md) làm audit trail.
- **Các điểm chỉnh sửa trọng yếu theo `R1-DO-003`:** Dùng ngày lịch & cohort **UTC** (DEV `[2025-01-01Z, 2026-01-01Z)`, HOLDOUT `[2026-01-01Z, 2026-11-28Z)`); giờ VN chỉ hiển thị bổ sung. H2 dùng 40 nến M15 `07:00–16:45 UTC`, `ATR(M15,14)[i]`, đúng công thức reclaim nguồn (không thêm full-range filter), tối đa 1 vị thế mở/lần, `ENTRY_INVALIDATED_BY_GAP` khi entry quote vượt SL trước khi vào. M1 fallback dùng event-state machine kiểm cả khả năng `entry → SL` ẩn trong OHLC; `< 30` mẫu spread/giờ → `SPREAD_DATA_INSUFFICIENT`; `0.02R` slippage chỉ áp M1 fallback; không force-close hồi tố tại `end_utc`; chỉ dùng `Initial_Risk_USD` thực tế làm mẫu số `1R`; parity mặc định `01–03/2025 UTC` kèm kiểm `>= 95%` cặp ghép đạt `<= 1 tick` & `<= 0.05R`.
- **`A-SCOPE-DEC-001`:** Giữ candidate `611cc0e`; cho phép PO compile/self-test/smoke test Demo theo `A-SPEC-001`; không sửa source Copilot, không mở rộng hành động giao dịch tự động, không coi panel lock là account-wide kill-switch, chưa tuyên bố Gate A PASS. Ghi backlog riêng: floating PnL & equity-based daily risk, consecutive-loss guard, news integration, scheduled Telegram performance reporting (giữ yêu cầu PO phê duyệt nếu thu hẹp Cổng A gốc).

## R1-DO-004 (Phase 0) — Erratum đặc tả R1 (`F01`, `F02`, `F03`)

Ngày 13/12/2026, áp dụng 3 erratum bắt buộc từ Tech Lead trước khi kiểm định dữ liệu DEV (`R1-DATA-001`), không đổi baseline `H1-G08`/`H2-G09` hay tiêu chí cổng:

- **F01 (`R1-T10`):** Sửa bất đẳng thức đảo dấu ở test gap entry: Long hợp lệ khi `Entry_Ask > SL` (và `Bid` chưa chạm/xuyên `SL`, kiểm `stops_level`); Short hợp lệ khi `Entry_Bid < SL` (và `Ask` chưa chạm/xuyên `SL`, kiểm `stops_level`). Bổ sung đủ 5 ca Long/Short (phía hợp lệ, bằng SL, xuyên SL, executable exit quote xuyên SL do spread, và vị thế đã mở trước gap); ghi `ENTRY_INVALIDATED_BY_GAP` khi vô hiệu entry, tách bạch với gap loss của vị thế đã mở.
- **F02 (`R1-T12B`):** Bổ sung đường đi hoàn chỉnh tương thích đầy đủ OHLC (`O=99, H=103, L=97, C=102`, spread=0, `BuyStop=101, SL=98, TP=102.5`): `99 → 101 (entry) → 98 (SL) → 97 → 103 → 102`.
- **F03 (`R1-T38`):** Chuẩn hóa fixture đối chiếu spread: Real Bid/Ask (`spread=0.30`) vs Modeled Bid/Ask (`spread=0.30`) cùng entry/exit quotes, volume, commission, contract spec phải cho PnL trước modeled slippage bằng nhau; không trừ spread lần hai; kiểm modeled slippage riêng.

## R1-DO-004 (Phase 1–7) — Kết quả kiểm định dữ liệu R1-DATA-001

Ngày 13/12/2026, hoàn tất kiểm kê và kiểm định dữ liệu hiện có cho R1 DEV:

- **Verdict:** **`DATA_PARTIAL`** (chưa mở `R1-DEV-ENGINE-001`).
- **Đã xác minh:** Broker `OANDA Global Markets Limited` / `OANDA_Global-Demo-1`, symbol `XAUUSD.sml` (`digits=3`, `point=0.001`, `contract_size=100`, `vol_min/step=0.001`, `stops_level=35`, `GD0_TZ_NY_CLOSE`), và dữ liệu `spreaddiag` 11/2026 (`24` ngày, `H00..H20` đủ `216–240` bar/giờ, `H22=0` rollover).
- **Còn thiếu (cần PO xuất trên MT5):** (1) Real ticks (hoặc M1) `XAUUSD.sml` từ `2024-07-01` đến `2026-01-01` UTC (gồm warm-up `>= 100 D1`, `>= 200 M15` + toàn bộ DEV 2025); (2) Lịch kinh tế USD 2025 (`BLOCKED_DATA_AUTHORITY`); (3) Spread theo giờ `01–10/2026` nếu 2025 buộc phải dùng M1 fallback. Hồ sơ lưu tại [R1_DATA_MANIFEST.md](research/R1_DATA_MANIFEST.md), [R1-DATA-001_DATA_QUALITY_REPORT.md](reviews/R1-DATA-001_DATA_QUALITY_REPORT.md), [R1_COST_MODEL_MANIFEST.md](research/R1_COST_MODEL_MANIFEST.md), [R1_CALENDAR_MANIFEST.md](research/R1_CALENDAR_MANIFEST.md), [R1_SYMBOL_SPECIFICATION.md](research/R1_SYMBOL_SPECIFICATION.md).

## R1-DO-006 — Di chuyển nhánh nghiên cứu GitHub & Triển khai R1-DATA-002

Ngày 14/12/2026, Tech Lead & Decision Owner ban hành chỉ thị `R1-DO-006`:

- **Nhánh nghiên cứu chính thức:** `research/r1-xauusd-quant-to-bot` tạo từ đúng checkpoint `d0c3cc656faedea86fc273b7fbf2fbabe3e74936` (kế thừa `b860898` và `08ca64d`), đã audit an toàn repo PUBLIC và push lên `origin`. Không merge/rebase `main`, giữ nguyên `dirty main` của PO và tag `ema920-closed`.
- **Quản trị Git mới:** Cho phép commit và push các thay đổi đã kiểm tra thuộc nhiệm vụ được cấp phép lên `research/r1-xauusd-quant-to-bot` (commit message chứa Task ID); không push `main`, không force-push.
- **Trạng thái chương trình:** `R1-DATA-002` đang triển khai; Data readiness hiện tại giữ **`DATA_PARTIAL`** cho tới khi kiểm định đủ dữ liệu. Lộ trình 12 giai đoạn lập tại [R1_ROADMAP.md](research/R1_ROADMAP.md).
- **Luồng A (độc lập):** Giữ nguyên candidate `611cc0e078fcfbd2d6f91ae3af130eddfeed233d` chờ PO compile và runtime verification (`A-GATE-001`).
