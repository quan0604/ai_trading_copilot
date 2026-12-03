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
