# Báo cáo bàn giao — GD0-INIT-001

- **Task ID:** GD0-INIT-001
- **Status:** READY FOR REVIEW
- **Workspace:** `C:\AI Trading Copilot`
- **Environment:** Windows 11 Home 10.0.26200; Git 2.52.0.windows.1; Python 3.13.1 (cài theo người dùng, đường dẫn cá nhân đã được ẩn); Node.js có sẵn; PowerShell 5.1 và Git Bash.
- **Git remote:** `origin` = `https://github.com/quan0604/ai_trading_copilot.git` (fetch và push). Remote đang **trống** (không có branch, không có commit, theo `ls-remote` và `gh repo view`). Repository **PUBLIC**.
- **Branch / HEAD SHA:** nhánh `main` (chưa có commit, HEAD chưa tồn tại). Chưa commit, chưa push, chưa fetch.

## 1. Khảo sát môi trường (chỉ đọc, không cài đặt, không đổi cấu hình)

| Thành phần | Kết quả |
|---|---|
| Thư mục workspace | Tồn tại; trước task là thư mục rỗng; không phải Git repo |
| Git | Có sẵn: `C:\Program Files\Git\cmd\git.exe` |
| Python | Có sẵn: 3.13.1 (Python Launcher `py` cũng có) |
| MetaTrader 5 — `C:\Program Files\MetaTrader 5` | terminal64 và MetaEditor64 bản 5.0.0.6230 |
| MetaTrader 5 — `C:\Program Files\MetaTrader 5 EXNESS` | terminal64 và MetaEditor64 bản 5.0.0.6230 |
| MetaTrader 5 — `C:\Program Files\Eightcap Global MT5 Terminal` | terminal64 và MetaEditor64 bản 5.0.0.6320 |

Có **ba** bản cài MT5. Chưa rõ bản nào PO dùng cho dự án. PO cần xác nhận bản sẽ dùng để compile EA v1.1 và chạy Strategy Tester (câu hỏi cần trả lời trước task 0.2).

## 2. Tài liệu nguồn

Gói `Leader_GD0_package.zip` trong thư mục Downloads của người dùng (SHA-256 `A6B639BBB1ABAE6BD39A46D4DA6282E952D0D4235F27FDEB3107331F76EA0E70`) chứa đủ 5 file theo yêu cầu. Không thiếu file nào nên không BLOCKED. Gói **không có** GD0-R1, nên không có ứng viên tham khảo nào được lưu.

Đã đọc đầy đủ: prompt Leader, bối cảnh dự án, preset JSON, Pine v3.1 (938 dòng), EA v1.0 (1 169 dòng).

## 3. File tạo mới

| File | Ghi chú |
|---|---|
| `README.md` | Mô tả dự án, mục tiêu GĐ0, cấu trúc, trạng thái |
| `AGENTS.md` | Quy tắc làm việc theo tài liệu Leader |
| `.gitignore` | Loại trừ `data/`, `reports/`, CSV/XLSX/HTM, log, credentials, token, chat ID, `.ex4`/`.ex5`, cache Python, file editor |
| `baseline/SHA256SUMS.txt` | Manifest SHA-256 cho baseline và preset |
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | Bản sao nguyên gốc |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | Bản sao nguyên gốc |
| `configs/02_CONFIG_PRESETS.json` | Bản sao nguyên gốc |
| `docs/requirements/00_PROMPT_LEADER_GD0.md` | Bản sao nguyên gốc |
| `docs/requirements/01_BOI_CANH_DU_AN.md` | Bản sao nguyên gốc |
| `docs/reviews/GD0-INIT-001_handover.md` | Báo cáo này |
| `.gitkeep` | Trong các thư mục rỗng: `data/mt5`, `data/tradingview`, `docs/gates`, `docs/reviews`, `docs/tasks`, `reports`, `src/pine`, `src/mql5`, `tests`, `tools` |

Thư mục đã tạo đủ theo cấu trúc yêu cầu: `docs/{requirements,tasks,reviews,gates}`, `baseline/{pine,mql5}`, `src/{pine,mql5}`, `configs`, `tools`, `tests`, `data/{tradingview,mt5}`, `reports`. `src/` cố ý để trống vì mã làm việc (Pine v3.1.1, EA v1.1) chỉ được tạo ở task 0.1 và 0.2.

Thư mục `.git/` được tạo bởi `git init -b main`. Không có file nào khác bị chỉnh sửa hay xóa.

## 4. SHA-256

Đã kiểm tra: bản sao trong dự án khớp byte với file trong gói nguồn (so sánh hash cho cả 5 file).

| File | SHA-256 |
|---|---|
| `baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine` | `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4` |
| `baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5` | `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07` |
| `configs/02_CONFIG_PRESETS.json` | `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e` |

Hash được kiểm tra lại từ `baseline/SHA256SUMS.txt`: cả 3 dòng đều OK. Preset JSON parse được, có đủ hai preset A và B.

Hash của hai file tài liệu Leader (không thuộc manifest baseline): `00_PROMPT_LEADER_GD0.md` = `26FFC6D5EFD3CCD4694347C334C110CFE079E4B8E98489BFA795F895D2F463D8`; `01_BOI_CANH_DU_AN.md` = `8B96CEC77109C8BFAB7F0EA86C8F2EC50677BF56C3DBC414200E4AF5287513F9`.

## 5. Kết quả Acceptance Criteria

| # | Tiêu chí | Kết quả |
|---|---|---|
| 1 | Workspace đúng đường dẫn | ĐẠT — `C:\AI Trading Copilot` |
| 2 | Đã kiểm tra Git và remote | ĐẠT — remote trống, PUBLIC, nhánh `main`, chưa có commit |
| 3 | Đủ tài liệu và mã nguồn gốc | ĐẠT — 5/5 file, khớp byte với gói |
| 4 | Baseline và preset có SHA-256 | ĐẠT — `baseline/SHA256SUMS.txt`, đã xác minh |
| 5 | Có README, AGENTS.md, .gitignore | ĐẠT |
| 6 | Không thay đổi logic mã nguồn gốc | ĐẠT — chỉ copy, không sửa; đã so hash |
| 7 | Không phát sinh thao tác push trái phép | ĐẠT — không commit, không push, không fetch, không force; chỉ `ls-remote` và `gh repo view` ở chế độ đọc |

Kiểm tra `.gitignore` bằng `git check-ignore`: `data/`, `reports/`, CSV, `.ex5`, `.env` và `creds*` đều bị loại trừ; `.gitkeep`, baseline, preset, README, AGENTS.md đều được theo dõi.

## 6. Ghi nhận khác biệt (không sửa, để Quant và MQL5 xử lý ở task 0.1 và 0.2)

1. **Mặc định Pine khác preset.** Ví dụ: `riskPct` mặc định 0.5 (A là 0.75); `needBeyond` mặc định bật (A tắt); `useWhip`, `useSep`, `useSess` mặc định tắt (A bật); `sessStr` mặc định `1400-2330` (A là `0600-2330`). Preset phải được áp đủ khi đối chiếu. Mặc định của EA v1.0 khớp với preset A.
2. **EA v1.0 chưa có Entry Extension** và chưa có input `Preset`/`CONFIG_ID` (đã biết, thuộc task 0.2). Pine đã có `rUseExt`/`rExtMax` nhưng mặc định tắt.
3. **Preset B** đặt `sessStr` = `0600-0000`. EA xử lý `00:00` như nửa đêm qua `ParseHHMM` và logic phiên có nhánh qua nửa đêm, nên hành vi có vẻ đúng khi đọc mã. Chưa kiểm chứng bằng chạy thật.
4. **Pine META chưa có `CONFIG_ID`**; dòng META hiện ghi version `"3.1"`. Đúng với phạm vi GĐ0 (task 0.1 sẽ thêm).

## 7. Rủi ro / Blocker

- **Không có blocker kỹ thuật.** Không có file nào thiếu.
- **Repository PUBLIC.** Rủi ro lộ mã chiến lược nếu commit. `.gitignore` đã loại trừ dữ liệu, nhưng `baseline/` và `configs/` **không** bị loại trừ. Chúng sẽ được commit khi TL duyệt, nên PO cần cho phép trước (theo prompt, mục D: không đưa mã chiến lược lên remote khi chưa được PO cho phép). **Cần PO quyết định: repository có được chuyển sang PRIVATE trước khi commit hay không.**
- **Ba bản MT5 khác nhau.** Cần PO xác nhận bản dùng cho dự án (xem mục 1).
- **EA v1.0 chưa từng được compile** trong môi trường có MetaEditor. Chưa kiểm tra compile trong task này (việc của PO, và task này không được compile để tránh tạo file `.ex5`).
- **Các điểm cần kiểm chứng theo checklist mục 6 của Leader:** pivot khi giá bằng nhau (điểm 8), PDH/PDL theo ranh giới ngày D1 của broker (điểm 9), và múi giờ server (điểm 4).
- **Chưa kiểm tra dữ liệu tick** của broker; việc này thuộc PO và cần tiêu chí ở mục 2 của prompt.

## 8. Git status

Trạng thái tại thời điểm báo cáo (nhánh `main`, chưa có commit, không có file nào staged):

```
?? .gitignore
?? AGENTS.md
?? README.md
?? baseline/
?? configs/
?? data/
?? docs/
?? reports/
?? src/
?? tests/
?? tools/
```

## 9. Đề xuất bước tiếp theo

1. **Tech Lead** nghiệm thu hồ sơ khởi tạo (README, AGENTS.md, `.gitignore`, `baseline/SHA256SUMS.txt`, báo cáo này).
2. **PO** quyết định: (a) repository giữ PUBLIC hay chuyển PRIVATE trước khi commit baseline và preset; (b) bản MT5 nào dùng cho dự án.
3. Sau khi TL và PO đồng ý: commit đầu tiên lên `main` (chỉ khi được phép), rồi push. Chưa thực hiện bước này.
4. Chuyển sang task **0.1** (Quant: Pine v3.1.1) và **0.2** (MQL5: EA v1.1) theo đường găng. Task 0.3 (checklist gửi PO) có thể gửi ngay. Đây là các task tiếp theo, chưa được bắt đầu trong task này.
5. Gửi PO checklist thông tin một lần duy nhất theo mục 6.3 của prompt Leader (broker, symbol, loại tài khoản, Digits, Point, múi giờ server, feed TradingView, lịch sử tick).
