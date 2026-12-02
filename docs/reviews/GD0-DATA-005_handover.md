# GD0-DATA-005-R2 — handover

## Trang thai

- **Task ID:** GD0-DATA-005-R2
- **Review history:** R1 CONDITIONAL PASS; R2 CHANGES REQUIRED defects addressed in this candidate, pending independent Tech Lead review.
- **Status:** READY FOR FINAL CODE REVIEW R2
- **Role:** Agent 03 — Data & Parity Engineer
- **Ngay bao cao:** 2026-12-01 (Asia/Ho_Chi_Minh)
- **Workspace:** `C:\AI Trading Copilot\.claude\worktrees\gd0-data-005`
- **Environment:** Windows, Python 3.13.1
- **Git remote:** `origin` = `https://github.com/quan0604/ai_trading_copilot.git`
- **Branch / HEAD:** `claude/gd0-data-005` / `d0b3019ce9e57817ee072aa5bf141637b1cd8e50`
- **Approved base:** `d0b3019ce9e57817ee072aa5bf141637b1cd8e50` (khop)
- **Feed Inspector source contract checked:** MQL5 HEAD `41c40a9787f0d5e35508fefeddba912e09813587` (read-only)
- **PR:** chua tao; khong commit/push/merge theo task.

## Cong viec da lam

- Mo dung candidate worktree `gd0-data-005`; truoc thay doi, status sach va HEAD khop approved base. Khong sua worktree Agent 01/02 hoac main.
- Mo rong `tools/parity_pine.py` doc TradingView CSV `Date/Day/Message` va `Ngày/Tin nhắn`, BOM, CSV quoting/multiline, van giu text parser; cot Date khong thay AUDIT2 key. Kind DIAG duoc tach rieng, kind la khong ro rang duoc bao UNVERIFIED.
- Chan zero spread khong tao tolerance=0. EA BAR va external quote samples chi tao dung sai diagnostic provisional; khong co duong nao trong tool danh dau tolerance formal. Report tach structural validation, operator-declared provenance (khong authenticated) va coverage (khong duoc chung minh boi attestation, sample count hay sample span). Absolute price differences van tinh khi tolerance UNVERIFIED.
- Them `tools/tick_inventory.py`: streaming CSV, cot/timezone khai bao ro, per-day/audit count, reversal, exact duplicate external sort online fan-in 64, gap classification, bid/ask/spread va quantile reservoir. RAM khong tang theo so tick: chunk co gioi han, day aggregation SQLite-backed voi buffer/cache/output limit, quantile reservoir co kich thuoc, gap sample toi da 100. Raw file mo read-only.
- Them `tools/feed_inspector.py`: Feed Inspector M5 schema, UTC close join chinh xac, duplicate/OHLC/status validation, audit va warmup; coverage differences duoc ghi unclassified neu khong co session calendar, tach khoi OHLC mismatch.
- Them Gate evidence summary vao parity Markdown va them source/provisional columns vao CSV. Gate 0 luon `NOT CLAIMED`; M01 khong bi loc khoi matching logic.
- Them fixture/regression test synthetic, CLI guide, regression report va cap nhat synthetic parity report.
- **R2 F01:** preflight raw/closure/output paths truoc khi doc; alias detection relative/absolute, symlink, hardlink va Windows case-insensitive; tu choi output ton tai va output-output collision; exclusive-create la lop chan ghi de tranh race. Regression bao toan SHA-256 raw/closure.
- **R2 F02:** tach `full_period_spread_stats` va `audit_window_spread_stats`, moi nhom co sign counts, invalid/valid/total counts va quantiles quality; quantiles eligible rieng chi gom spread duong. Bon reservoir co capacity, seed va rank-error estimate rieng; khong kich hoat formal spread verification.
- **R2 F03:** source MQL5 contract duoc kiem tra read-only; adapter nhan `BAR` va UTC dang `YYYY.MM.DD HH:MM:SSZ`, join exact UTC, tach `DST_AMBIGUOUS`/`QUERY_ERROR`/`RUN_STATUS`, va bao `UNKNOWN_RECORD_TYPE`. Synthetic fixture khong chua feed that.

## Bang chung R1 do Tech Lead cung cap

Tech Lead bao da tu xac minh SHA-256 ZIP R1, manifest 49/49, regression 73/73 PASS va frozen hashes. Tech Lead cung xac nhan TradingView CSV A/B doc duoc; chi tiet giao dich A/B duoc giu ngoai review bundle. Spread verification van `UNVERIFIED`. Day la evidence Leader gui trong task R2, khong phai ket qua chay lai trong review nay; parity sources khong sua o R2.

## Acceptance criteria

| Tieu chi | Trang thai | Ghi chu |
|---|---|---|
| Baseline va regression | PASS (synthetic) | Baseline goc 57/57 PASS; Tech Lead ghi nhan 73/73 truoc R2; candidate R2 regression hien tai 79/79 PASS (73 cu + 6 moi). |
| R2 F01 output collision protection | PASS (synthetic) | JSON/daily/closure/raw alias collision, output-output collision va output co san bi tu choi; raw/closure SHA-256 giu nguyen. Chua chay raw tick thuc. |
| R2 F02 audit-window spread statistics | PASS (synthetic) | Full median=1.0; audit median=0.1, sample count=1 theo fixture ba ngay; zero/am van nam trong quality stats; positive-only statistics duoc tach va memory reservoir bounded. |
| R2 F03 Feed Inspector BAR schema | PASS (synthetic) | Fixture theo MQL5 source: `BAR`, dot-date UTC Z, DST marker trong cot UTC, QUERY_ERROR/RUN_STATUS, unknown type; exact close join/OHLC comparison test. Real export chua rerun trong R2. |
| CSV TradingView ho tro truc tiep | PASS | Fixture synthetic kiem tra hai bo header, BOM, quoting, comma va newline. |
| Zero/missing/invalid/provisional spread | PASS (synthetic) | Zero khong tao PASS; missing/invalid/provenance/coverage khong duoc verify; operator attestation khong duoc xem la provenance hay completeness; absolute price diffs van co. |
| Tick utility memory complexity | PASS (synthetic stress) | External duplicate sort 24-byte keys, fan-in 64 va online merge; reservoir; SQLite daily aggregation co bounded buffer/cache/JSON cap; gap sample cap 100. Chua chay raw 9GB. |
| Feed Inspector coverage / values | PASS (synthetic) | Exact UTC bar-close join; duplicate keys, invalid OHLC, malformed fields va coverage duoc bao; market closure khong tu suy khi thieu calendar. Real data chua chay lai trong R2. |
| Synthetic fixtures khong chua du lieu giao dich that | PASS | Tat ca fixture moi co nhan SYNTHETIC; khong co real PO input. |
| Baseline/Pine/EA/preset khong thay doi | PASS | SHA-256 khop manifest; manifest khong doi. |
| CLI guide/regression report | PASS | Lenh rieng cho Pine/EA A/B, Feed Inspector va raw tick; schema, epoch unit/timezone, output va no-upload note. |
| Real tick qualification | UNVERIFIED / BLOCKED BY INPUT | Chua co raw tick path/schema/timezone. |
| M02 separation reconstruction | UNVERIFIED / BLOCKED BY INPUT | Chua co BAR/CANDIDATE va Pine OHLC/EMA values. |
| Gate 0 | NOT CLAIMED | Jaccard 90% chua duoc PO phe duyet; khong tuyen bo Gate PASS. |

## File thay doi / tao moi

- **Code:** `tools/parity.py`, `tools/parity_ea.py`, `tools/parity_pine.py`, `tools/parity_schema.py` (sua); `tools/tick_inventory.py`, `tools/feed_inspector.py` (moi).
- **Tests/fixtures:** `tests/test_data005.py`, cap nhat `tests/fixtures/synthetic/make_fixtures.py` va README; them `pine_tv_csv_vi_SYNTHETIC.csv`, `pine_tv_csv_en_SYNTHETIC.csv`, `feed_inspector_m5_SYNTHETIC.csv`, `tick_inventory_SYNTHETIC.csv`.
- **Docs/reports:** `docs/guides/GD0-DATA-005_cli_guide.md`, regression report nay, `docs/reviews/GD0-DATA-005_regression_report.md`; cap nhat `reports/summary/SYNTHETIC_parity_report_V31-A-20261127.{md,csv}`.
- **Review ZIP R2:** `C:\AI Trading Copilot-review\GD0-DATA-005_R2_final_review_bundle_20261201.zip` (ngoai Git; SHA-256 companion `.sha256`). R1 ZIP duoc giu nguyen.
- **Frozen hashes:** Pine `c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4`; EA `55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07`; preset `146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e`.

## Blocker va viec can PO/Tech Lead cung cap

Khong co local report GD0-DATA-004, Feed Inspector export that hay raw tick export trong pham vi worktree nay. Khong file du lieu thuc nao duoc dua vao review bundle.

1. Khi PO cho duong dan va schema raw tick, dung command trong CLI guide; PO xac nhan timestamp unit/timezone/session va du tru scratch disk truoc khi chay. Raw tick giu local, khong upload.
2. Feed Inspector real export duoc Leader rerun local voi lenh trong CLI guide de tai kiem BAR count, exact UTC join va OHLC; khong copy raw export vao review bundle.
3. M02 separation reconstruction nam ngoai pham vi R2, con `UNVERIFIED`; can Leader giao task rieng va cung cap evidence phu hop. DIAG contract chua duoc tich hop.

## Git status / de xuat

- Thay doi con local, chua commit/push; HEAD van la approved base SHA. R2 dung lai tai `READY FOR FINAL CODE REVIEW R2`.
- Khong co file raw tick/data real trong diff. Synthetic report/fixture duoc giu trong pham vi cho phep.
- De xuat Tech Lead kiem review ZIP R2, code, hash va test results. TradingView/EA A/B da duoc Tech Lead kiem tu R1; khong chay lai parity trong R2 va khong dua numerical trading evidence vao bundle. Feed Inspector that can duoc Leader rerun de kiem BAR count, audit coverage va exact OHLC; raw tick 9 GB chua chay cho den khi F01 duoc chap nhan va PO xac nhan schema/unit/timezone/session info. Spread inventory khong la formal verification. Jaccard 90% chua duoc PO chap thuan; Gate 0 khong duoc tuyen bo PASS.
