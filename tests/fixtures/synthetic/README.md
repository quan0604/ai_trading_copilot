# Fixture SYNTHETIC (GD0-DATA-003)

> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Toan bo gia tri do `make_fixtures.py` sinh ra de kiem tra
> parser va bo doi chieu. Khong phai output TradingView, MT5, khong phai bang chung chien luoc.
> Khong chua so tai khoan, token, chat ID, MetaQuotes ID hay duong dan ca nhan.

## Thanh phan

| File | Noi dung | Chuan |
|---|---|---|
| `pine_audit_v311_SYNTHETIC.txt` | Log Pine AUDIT2 v3.1.1: META 18 token, POSITION 32 token, CONFIG_ID o cuoi | PR #1 `docs/contracts/pine_audit2_v311.md` |
| `pine_audit_v311_PR1_SYNTHETIC.txt` | Bản fixture 9 dòng được lấy nguyên văn từ PR #1, dùng test parser liên hợp | PR #1 commit `560ea74d137fc272e0183ffc496a7d82e9b5dcb5` |
| `pine_audit_v31_legacy_SYNTHETIC.log` | Log Pine v3.1 (META 17, POSITION 31, khong CONFIG_ID). Chi de chan doan | Ket qua bat buoc la UNVERIFIED |
| `ea_csv_SYNTHETIC/*.csv` | EA 1.1, du 9 KIND, CRLF, ASCII, moi dong co `config_id,run_id` | PR #2 `docs/contracts/mt5_audit_v11.md` |
| `evidence_SYNTHETIC.csv` | 1 dong bang chung (HYPOTHESIS) cho khoa C | Cot: signal_close_utc_ms,dir,cause,status,evidence |
| `pine_tv_csv_vi_SYNTHETIC.csv`, `pine_tv_csv_en_SYNTHETIC.csv` | TradingView Date/Message CSV; BOM, comma/quote, newline trong Message; Date co chu y khong trung signal key | Parser compatibility |
| `feed_inspector_m5_SYNTHETIC.csv` | Schema Feed Inspector 13 cot theo MQL5; record `BAR`, UTC `YYYY.MM.DD HH:MM:SSZ`, note quoted, duplicate, `QUERY_ERROR`, `RUN_STATUS`, `DST_AMBIGUOUS` trong cot UTC va unknown type | Adapter regression |
| `tick_inventory_SYNTHETIC.csv` | Tick gia lap co duplicate, reversal, gap, spread am/zero, invalid sample | Streaming inventory regression |
| `make_fixtures.py` | Sinh lai toan bo fixture (xac dinh, chay lai duoc) | |

Bon CSV synthetic cua GD0-DATA-005 (`pine_tv_csv_vi`, `pine_tv_csv_en`, `feed_inspector_m5`, `tick_inventory`) dung CRLF dong nhat; generator ghi newline ro rang de fixture va diff bundle on dinh.

Cua so kiem tra: `--from 1793699700000 --to 1793705400000` (epoch ms, bao gom - loai tru).
CONFIG_ID: `V31-A-20261127`. RUN_ID EA: `1793600000`.

## Kich ban

Khoa = `signal_close_utc_ms` (moc dong nen M5, UTC). Huong: 1 long, -1 short.

| Kich ban | Khoa (UTC) | TV (ORDER) | EA (SIGNAL) | Ket qua ky vong |
|---|---|---|---|---|
| A | 2026-11-03 10:00 | co, co FILL, ket thuc TP | co | MATCHED, ca hai leg TP |
| B | 2026-11-03 10:15 | co, co FILL, ket thuc SL | co | MATCHED, ca hai leg SL (khong duoc doc la TP) |
| C | 2026-11-03 10:30 | co, NO_FILL | khong | TV_ONLY |
| D | 2026-11-03 10:45 | khong | co | EA_ONLY |
| E | 2026-11-03 11:00 | co, NO_FILL, long (1) | co, short (-1) | WRONG_DIRECTION (dem trong ca hai tong, khong MATCHED) |
| F | 2026-11-03 11:15 | co, co FILL, ket thuc SL | co, SL ban dau lech +0.50 | MATCHED; muc sl_initial vuot dung sai 0.125 |
| I | 2026-11-03 11:30 | co, NO_FILL | khong | Ngoai cua so (khoa = moc loai tru) |

Ket qua ky vong khi chay voi CONFIG `V31-A-20261127` va cua so tren:

- TV 5, EA 5, MATCHED 3 (A, B, F), TV_ONLY 1 (C), EA_ONLY 1 (D), WRONG_DIRECTION 1 (E), I ngoai cua so.
- Jaccard 3/7 = 42.86%; ket luan `THRESHOLD_NOT_MET`.
- Dung sai chuan chua duoc xac minh tu fixture EA-only; `0.125` (0.5 x median EA BAR spread 0.25) chi la diagnostic/provisional. Muc `sl_initial` co chenh lech lon nhat 0.50; khong xem so sanh nay la price parity PASS.
- `SUMMARY.rejectedOrders` = 3 khớp 3 cảnh báo `NO_FILL` (C, E, I), kể cả ngoài audit window vì bộ đếm SUMMARY là toàn chart history.
- `SUMMARY.fillMismatches` = 0 trong fixture; trường này theo `stMismatch`, tức actual entry lệch planned entry. `qtyMismatches` theo `stQtyMismatch`; `SIZE_REJECT` là record riêng trong audit window.
- Log v3.1 (legacy) cho cung so dem nhung ket luan `UNVERIFIED`.

## Chay lai

```powershell
python tests/fixtures/synthetic/make_fixtures.py
python -m unittest discover -s tests -v
```

`make_fixtures.py` ghi de cac file tren. Khong sua tay file SYNTHETIC; neu can thay doi kich ban,
sua `SCENARIOS` trong `make_fixtures.py`, chay lai, va cap nhat bang o tren va test trong `tests/`.
