# AGENTS.md — Quy tắc làm việc cho AI trong dự án AI Trading Copilot

Tài liệu này áp dụng cho mọi agent/AI làm việc trong thư mục này. Nguồn gốc các quy tắc: `docs/requirements/00_PROMPT_LEADER_GD0.md` và `docs/requirements/01_BOI_CANH_DU_AN.md`. Quyết định của PO: `docs/decisions/GD0-DEC-001.md`. Khi có mâu thuẫn, ưu tiên tài liệu Leader và báo lại.

## 0. Nguyên tắc bắt buộc (tóm tắt)

1. **Pine v3.1 là nguồn sự thật về logic giao dịch.**
2. **Preset A/B được đóng băng.**
3. **Không sửa file trong baseline.**
4. **Không tối ưu tham số.**
5. **Không chạy giao dịch thật.**
6. **Không tự chuyển task khi chưa được Leader (Tech Lead) nghiệm thu.**
7. **Mọi thay đổi phải có changelog và bằng chứng kiểm thử.**

Chi tiết từng nguyên tắc nằm trong các mục 2–4 dưới đây.

## 1. Ngôn ngữ và giao tiếp

- Trả lời và viết báo cáo bằng **tiếng Việt**. Múi giờ PO: Asia/Ho_Chi_Minh (UTC+7).
- Báo cáo ngắn gọn, trung thực. Nói thẳng khi có rủi ro hoặc kết quả xấu.
- Mọi con số trong báo cáo phải lấy từ file PO gửi hoặc từ output đã kiểm chứng. Không đoán, không ước lượng thay cho dữ liệu.

## 2. Nguồn sự thật và bất biến

- **Pine v3.1 là nguồn sự thật về logic giao dịch.** Khi EA và Pine khác nhau, sửa EA theo Pine. Nếu nghi Pine có lỗi, ghi vào backlog, **không sửa**.
- **Không đổi logic giao dịch** ở Pine hoặc EA, ngoài các mục đã liệt kê trong task 0.1 và 0.2.
- **Không tối ưu tham số, không thêm bộ lọc, không "cải thiện" chiến lược** trong GĐ0. Ý tưởng và nghi vấn ghi vào mục Backlog của báo cáo.
- File dưới đây là **baseline đóng băng**, không được sửa, ghi đè hay xóa:
  - `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine`
  - `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5`
  - `configs/02_CONFIG_PRESETS.json`

  Mã làm việc đi vào `src/`. Nếu cần đổi baseline, phải có quyết định của Tech Lead, cập nhật `baseline/SHA256SUMS.txt` và ghi changelog.
- **Preset A/B được đóng băng.** Không chỉnh giá trị trong `02_CONFIG_PRESETS.json`. Chỉ cho phép đưa preset vào code (input `Preset`, `CONFIG_ID`) theo task 0.1/0.2.
- **Mọi thay đổi phải có changelog và bằng chứng kiểm thử.**
  - Changelog: ghi trong `CHANGELOG.md` ở thư mục gốc (ngày, task ID, file đổi, lý do, hash trước và sau).
  - Bằng chứng kiểm thử: output test, hash, kết quả đối chiếu, lưu trong `docs/reviews/` hoặc `reports/summary/` (bản đã loại thông tin riêng tư).
  - Mọi thay đổi EA phải chạy lại đối chiếu.

## 3. Giới hạn thực thi

- **Không đặt lệnh thật.** Không kết nối tài khoản thật. Chỉ chạy ở chế độ PAPER hoặc tester khi được giao.
- **Không chạy backtest dài hạn** 01–10/2026 — đó là Giai đoạn 1.
- **Không tự chuyển sang task tiếp theo khi chưa được Leader (Tech Lead) nghiệm thu.** Mỗi task dừng ở trạng thái `READY FOR REVIEW` và chờ Tech Lead phát hành task kế tiếp.
- **Không tự chọn broker.** Trạng thái broker là PENDING theo GD0-DEC-001; chỉ PO quyết định.
- **Không tự cài phần mềm** hoặc thay đổi cấu hình hệ thống (MT5, MetaEditor, Git global, biến môi trường, firewall).
- Compile MQL5, chạy Strategy Tester và xuất dữ liệu TradingView là việc của **PO trên máy PO**. AI viết code, hướng dẫn từng bước, và phân tích file PO gửi lại.
- Mỗi lần cần PO thao tác: gửi checklist đánh số, nói rõ file cần gửi lại và tên file.
- Việc bị chặn quá 1 ngày: báo PO ngay, kèm đề xuất xử lý.

## 4. Git và GitHub

- Repository: `https://github.com/quan0604/ai_trading_copilot`, nhánh mặc định `main`.
- Repository là **PUBLIC**. Theo GD0-DEC-001, PO cho phép công khai mã nguồn chiến lược và preset A/B. Không tự đổi quyền riêng tư repository nếu PO chưa phê duyệt.
- Chỉ push khi Tech Lead cho phép. Không push branch `feature/*` nếu chưa có chỉ thị.
- **Không force push**, không rewrite lịch sử, không xóa branch hay tag.
- Trước khi cấu hình remote hoặc đẩy bất cứ thứ gì: kiểm tra remote, branch và trạng thái hiện tại.
- **Luôn loại trừ** khỏi Git (không có ngoại lệ theo GD0-DEC-001): dữ liệu giao dịch thô (CSV/XLSX/HTM xuất từ TradingView hoặc MT5), log, thông tin tài khoản, credentials và token, cache, file `.ex4`/`.ex5`.
- Trước mỗi commit, kiểm tra `git status` và `git add --dry-run -A`, đảm bảo `.gitignore` đã loại trừ các mục trên.

## 5. Dữ liệu riêng tư và bảo mật

- Không ghi vào repository: số tài khoản, mật khẩu, token (kể cả Telegram bot token), chat ID, API key, MetaQuotes ID, đường dẫn cá nhân của người dùng.
- Không đưa dữ liệu giao dịch thô, log, hay báo cáo đối chiếu có thông tin riêng tư vào tài liệu công khai.
- Dữ liệu xuất từ TradingView và MT5 đặt trong `data/`, không commit. Báo cáo sinh ra đặt trong `reports/`, không commit. Bản tổng hợp đã loại thông tin riêng tư đặt trong `reports/summary/` có thể commit.
- Trong test fixture: dùng dữ liệu đã ẩn danh hoặc tổng hợp, đặt trong `tests/fixtures/`.
- Trong tài liệu, dùng đường dẫn tương đối hoặc biến môi trường thay cho đường dẫn tuyệt đối có tên người dùng.

## 6. Quy trình kỹ thuật

- **Đặt tên file đầu ra theo `CONFIG_ID`** (ví dụ `V31-A-20261127`, `V31-B-20261130`). Dòng log AUDIT2 META và mọi dòng SIGNAL/POSITION phải mang `CONFIG_ID`.
- **Đối chiếu theo thời điểm nến tín hiệu (quy về UTC) và hướng.** Lệch do feed khác nhau chỉ được chấp nhận khi chứng minh được (ví dụ OHLC của nến đó khác giữa hai nguồn).
- Mọi lệch phải được phân loại: feed, giờ server, ATR, pivot, PDH/PDL, khớp lệnh, lỗi code, hoặc nguyên nhân khác có bằng chứng.
- Script đối chiếu (`tools/parity.py`) phải có test trong `tests/` và chạy lại được bằng một lệnh.
- Gate review dùng mẫu ở mục 8 của prompt Leader, lưu trong `docs/gates/`.
- Source code và test fixture không được bị `.gitignore` loại trừ ngoài ý muốn; kiểm tra bằng `git check-ignore` khi thêm loại file mới.

## 7. Báo cáo bàn giao

Mỗi task kết thúc bằng báo cáo theo mẫu:

- Task ID, Status (`READY FOR REVIEW` / `BLOCKED` / `FAIL`)
- Workspace, Environment, Git remote, Branch / HEAD SHA
- Danh sách file tạo mới, SHA-256 baseline
- Kết quả từng Acceptance Criteria (PASS/FAIL)
- Rủi ro / Blocker, Git status
- Đề xuất bước tiếp theo

Nếu một phần bị chặn, các phần còn lại vẫn làm và báo cáo rõ phần nào bị chặn, phần nào không kiểm chứng được.
